"""Dated public source catalogue, never skill activation or scanner admission."""
import hashlib
import json
from pathlib import Path
import unittest

from agent_skills_exchange.dependencies import plan_dependencies, validate_manifest
from agent_skills_exchange.packages import validate_lock

ROOT=Path(__file__).resolve().parents[1]
RELEASE=ROOT/'releases/marketplace-2026.12.07'


class ReleaseCatalogueTests(unittest.TestCase):
    def test_exact_package_manifests_locks_and_dependency_closure(self):
        catalog=json.loads((RELEASE/'package-catalog.json').read_text())
        locks=json.loads((RELEASE/'package-locks.json').read_text())
        self.assertEqual(len(catalog['packages']),92)
        self.assertEqual(len(locks),92)
        ids=set()
        for item in catalog['packages']:
            ref=item['ref'];name=ref['id']
            with self.subTest(skill=name):
                self.assertNotIn(name,ids);ids.add(name)
                validate_manifest(item['manifest']);validate_lock(locks[name])
                self.assertEqual(locks[name]['ref'],ref)
                plan=plan_dependencies(catalog,name,item['manifest']['features'],
                    dict(os='linux',distribution='ubuntu',version='24.04',architecture='x86_64'))
                self.assertTrue(plan['plan_only']);self.assertFalse(plan['approval_granted'])
                self.assertFalse(plan['artifact_integrity_verified'])
        self.assertEqual(ids,set(locks))

    def test_public_pins_and_unchanged_qualified_catalogue(self):
        pins=json.loads((RELEASE/'source-pins.json').read_text())
        self.assertEqual(len(pins['collections']),11)
        self.assertFalse(pins['activation_approved'])
        for record in pins['collections']:
            self.assertTrue(record['source'].startswith('https://github.com/agent-skills-exchange/'))
            self.assertRegex(record['revision'],r'^[a-f0-9]{40}$')
        for name,digest in pins['qualified_artifacts'].items():
            self.assertEqual(hashlib.sha256((RELEASE/name).read_bytes()).hexdigest(),digest)
        self.assertEqual(pins['core_implementation_revision'],'d2aa6729962df0bd21eed4eed4dce8b46567ed6e')


if __name__=='__main__':unittest.main()
