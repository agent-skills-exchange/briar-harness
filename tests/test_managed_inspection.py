# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic managed-host contract tests, not real scanner/admission proof."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import stat
import tempfile
import unittest

from agent_skills_exchange.dependencies import DependencyError
from agent_skills_exchange.managed_inspection import verify_managed_inspection_evidence
from agent_skills_exchange.packages import fetch_package
from test_skill_packages import package_lock, download


def encoded(value):
    return json.dumps(value, sort_keys=True).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class ManagedInspectionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.cache = self.root / 'cache'
        self.lock = package_lock()
        cached = fetch_package(self.lock, self.cache, download=download)
        self.content = Path(cached['content'])
        self.bundle = self.root / 'bundle'
        self.bundle.mkdir(mode=0o700)
        shutil.copytree(self.content, self.bundle / 'source')
        contents = {'': ['directory', stat.S_IMODE((self.bundle / 'source').stat().st_mode)]}
        for row in self.lock['files']:
            path = self.bundle / 'source' / row['path']
            contents[row['path']] = ['file', stat.S_IMODE(path.stat().st_mode), sha(path.read_bytes())]
        self.manifest = dict(format='skillspector-source-v1', contents=contents)
        self.report = dict(execution_successful=True, skill=dict(source='/mnt'),
            metadata=dict(skillspector_version='2.13.9',llm_requested=False,
                          meta_analysis_applied=False,inference_usage=[]),
            suppressed_count=0,suppressed=[],issues=[],risk_assessment=dict(score=0,severity='LOW'),
            components=[dict(path=r['path'],size_bytes=r['size']) for r in self.lock['files']],
            analysis_completeness=dict(execution_successful=True,is_complete=True,status='complete',
                total_components=2,scanned_components=2,fully_inspected_files=2,
                partially_inspected_files=0,entirely_uninspected_files=0,
                ledger_exceptions=[],scope_exclusions=[],limitations=[]))
        self.pin = dict(version='2.13.9')
        self.run = dict(format='skillspector-custody-v1',source_origin=str(self.content),
            maximum_score=50,scanner_executable_sha256='a'*64,
            integration_sha256={'fixture.py':'b'*64},limits={'seconds':120})
        self.worker = dict(returncode=0,scanner_exit=0,summary='synthetic OK',
            presentation_requires_review=False,
            verdict=dict(passed=True,status='OK',score=0,severity='LOW'))
        self.decision = dict(format='skillspector-decision-v1',accepted=True,
            recommendation='passed-static-checks',not_installation_approval=True,
            job=dict(returncode=0,stopped=True,runtime_removed=True,stdout='synthetic OK'))
        self.expected = dict(scanner_executable_sha256='a'*64,
            integration_sha256={'fixture.py':'b'*64},limits={'seconds':120},
            source_origin=str(self.content))
        self.seal()

    def seal(self, report_raw=None):
        report_raw = encoded(self.report) if report_raw is None else report_raw
        self.run['scanner_pin_sha256'] = sha(encoded(self.pin))
        self.worker.update(report_sha256=sha(report_raw),report_bytes=len(report_raw),
            run_sha256=sha(encoded(self.run)),source_manifest_sha256=sha(encoded(self.manifest)))
        self.decision.update(run_sha256=sha(encoded(self.run)),inspection_sha256=sha(encoded(self.worker)))
        self.expected.update(decision_sha256=sha(encoded(self.decision)),scanner_pin_sha256=sha(encoded(self.pin)))
        for name,value in [('decision',self.decision),('run',self.run),('inspection',self.worker),
                           ('source-manifest',self.manifest),('scanner-pin',self.pin)]:
            (self.bundle / (name+'.json')).write_bytes(encoded(value))
        (self.bundle / 'report.json').write_bytes(report_raw)

    def custody(self, bundle):
        self.assertEqual(bundle,self.bundle)
        return dict(accepted=True,integrity_verified=True,
            report_sha256=self.worker['report_sha256'],source_manifest_sha256=self.worker['source_manifest_sha256'])

    def assessor(self, report, maximum, scanner_exit):
        self.assertEqual((maximum,scanner_exit),(50,0))
        return copy.deepcopy(self.worker['verdict'])

    def verify(self, **kwargs):
        options = dict(expected=self.expected,verify_custody=self.custody,assess_report=self.assessor)
        options.update(kwargs)
        return verify_managed_inspection_evidence(self.lock,self.cache,self.bundle,**options)

    def test_synthetic_contract_pass_is_not_authority(self):
        result = self.verify()
        self.assertTrue(result['inspection_passed'])
        for field in ('approval_granted','activated','receipt_is_authority',
                      'expected_identity_origin_verified','scanner_runtime_verified'):
            self.assertIs(result[field],False)

    def test_missing_noop_and_boolean_verifiers_fail(self):
        for key in ('verify_custody','assess_report'):
            for value in (None,lambda *_:None,lambda *_:True):
                with self.subTest(key=key,value=value),self.assertRaises(DependencyError):
                    self.verify(**{key:value})

    def test_decision_identity_must_be_independently_supplied(self):
        self.expected['decision_sha256']='0'*64
        with self.assertRaises(DependencyError):self.verify()

    def test_run_bindings_cannot_be_substituted(self):
        for field,value in [('source_origin','/different'),('maximum_score',51),
            ('limits',{'seconds':121}),('integration_sha256',{'fixture.py':'c'*64}),
            ('scanner_executable_sha256','d'*64)]:
            with self.subTest(field=field):
                before=copy.deepcopy(self.run);self.run[field]=value;self.seal()
                with self.assertRaises(DependencyError):self.verify()
                self.run=before;self.seal()

    def test_unknown_report_and_pin_versions_fail(self):
        for target in (self.report['metadata'],self.pin):
            key='skillspector_version' if target is self.report['metadata'] else 'version'
            target[key]='2.8.2';self.seal()
            with self.assertRaises(DependencyError):self.verify()
            target[key]='2.13.9';self.seal()

    def test_failed_pending_and_unstopped_jobs_fail(self):
        cases=[(self.decision,'accepted',False),(self.decision,'recommendation','needs-review'),
            (self.decision['job'],'returncode',1),(self.decision['job'],'stopped',False),
            (self.decision['job'],'runtime_removed',False),(self.worker,'scanner_exit',1),
            (self.worker,'returncode',1),(self.worker,'presentation_requires_review',True)]
        for target,key,value in cases:
            with self.subTest(key=key,value=value):
                old=target[key];target[key]=value;self.seal()
                with self.assertRaises(DependencyError):self.verify()
                target[key]=old;self.seal()

    def test_partial_caveated_and_excluded_work_fails(self):
        coverage=self.report['analysis_completeness']
        for key,value in [('status','partial'),('status','complete_with_caveats'),('is_complete',False),
            ('fully_inspected_files',1),('partially_inspected_files',1),('ledger_exceptions',['gap']),
            ('scope_exclusions',['excluded']),('limitations',['unknown'])]:
            with self.subTest(key=key,value=value):
                old=coverage[key];coverage[key]=value;self.seal()
                with self.assertRaises(DependencyError):self.verify()
                coverage[key]=old;self.seal()

    def test_findings_suppressions_and_llm_fail(self):
        cases=[(self.report,'issues',[{'severity':'LOW'}]),(self.report,'suppressed_count',1),
            (self.report,'suppressed',[{}]),(self.report['metadata'],'llm_requested',True),
            (self.report['metadata'],'meta_analysis_applied',True),
            (self.report['metadata'],'inference_usage',[{}]),
            (self.report['risk_assessment'],'score',51),(self.report['risk_assessment'],'severity','HIGH')]
        for target,key,value in cases:
            with self.subTest(key=key):
                old=target[key];target[key]=value;self.seal()
                with self.assertRaises(DependencyError):self.verify()
                target[key]=old;self.seal()

    def test_report_component_and_mount_must_match(self):
        self.report['components'][0]['size_bytes']+=1;self.seal()
        with self.assertRaises(DependencyError):self.verify()
        self.report['components'][0]['size_bytes']-=1
        self.report['skill']['source']='/elsewhere';self.seal()
        with self.assertRaises(DependencyError):self.verify()

    def test_changed_snapshot_extra_file_and_symlink_fail(self):
        source=self.bundle/'source'/'SKILL.md'
        original=source.read_bytes();source.write_bytes(b'changed')
        with self.assertRaises(DependencyError):self.verify()
        source.write_bytes(original)
        extra=self.bundle/'source'/'extra';extra.write_text('unexpected')
        with self.assertRaises(DependencyError):self.verify()
        extra.unlink();extra.symlink_to(source)
        with self.assertRaises(DependencyError):self.verify()

    def test_missing_custody_and_report_failure_fail(self):
        for result in ({},dict(accepted=False,integrity_verified=True),
                       dict(accepted=True,integrity_verified=True,report_sha256='0'*64)):
            with self.assertRaises(DependencyError):self.verify(verify_custody=lambda *_:result)
        with self.assertRaises(DependencyError):self.verify(assess_report=lambda *_:dict(passed=False,status='FAIL'))

    def test_evidence_mutation_during_callback_fails(self):
        def mutate(*args):
            (self.bundle/'decision.json').write_bytes(b'{}')
            return self.custody(*args)
        with self.assertRaises(DependencyError):self.verify(verify_custody=mutate)

    def test_cache_mutation_during_callback_fails(self):
        def mutate(*args):
            (self.content/'SKILL.md').write_bytes(b'changed')
            return self.custody(*args)
        with self.assertRaises(DependencyError):self.verify(verify_custody=mutate)

    def test_duplicate_fields_and_nonfinite_reports_fail(self):
        for raw in (b'{"issues":[],"issues":[]}',b'{"score":NaN}'):
            self.seal(report_raw=raw)
            with self.assertRaises(DependencyError):self.verify()

    def test_host_exception_text_is_redacted(self):
        for error in (RuntimeError,DependencyError):
            def fail(*_):raise error('private-error-text')
            with self.assertRaises(DependencyError) as caught:self.verify(verify_custody=fail)
            self.assertNotIn('private-error-text',str(caught.exception))

    def test_extra_empty_directory_is_not_part_of_the_package(self):
        extra=self.bundle/'source'/'extra';extra.mkdir()
        self.manifest['contents']['extra']=['directory',stat.S_IMODE(extra.stat().st_mode)]
        self.seal()
        with self.assertRaises(DependencyError):self.verify()


if __name__=='__main__':unittest.main()
