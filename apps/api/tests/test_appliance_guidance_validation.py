"""Guidance configuration must fail closed without breaking inventory on malformed URLs."""
import json
import unittest
from unittest.mock import patch
from flask import Flask
from app.appliance_model import guidance_rules
from app.business_rules import resolve
from app.db import DomainError


class ApplianceGuidanceValidation(unittest.TestCase):
    def rule(self, url):
        return {'id': 'manual', 'event_type': 'general', 'category': 'all',
                'title': 'Manual', 'steps': ['Consult the manual.'], 'source_url': url}

    def test_malformed_authorities_are_domain_errors(self):
        for url in ('https://[invalid', 'https://example.com:bad/manual',
                    'https://example.com:65536/manual', 'https://example.com\\@evil.test/',
                    'https://example.com/\x7f'):
            with self.subTest(url=url), self.assertRaises(DomainError) as error:
                guidance_rules([self.rule(url)])
            self.assertEqual(error.exception.code, 'invalid_rule')

    def test_valid_optional_references_remain_supported(self):
        for url in (None, 'https://example.com/manual', 'https://[2001:db8::1]:443/manual'):
            with self.subTest(url=url):
                rules = [self.rule(url)]
                self.assertEqual(guidance_rules(rules), rules)

    def test_bad_environment_and_persisted_rule_are_recoverable_domain_errors(self):
        app = Flask(__name__)
        bad = [self.rule('https://[invalid')]
        with app.app_context():
            app.config['APPLIANCE_GUIDANCE_JSON'] = json.dumps(bad)
            with patch('app.business_rules.one', return_value=None), self.assertRaises(DomainError):
                resolve(None, 'appliances.guidance_rules')
            row = {'value': bad}
            with patch('app.business_rules.one', return_value=row), self.assertRaises(DomainError):
                resolve(None, 'appliances.guidance_rules')


if __name__ == '__main__':
    unittest.main()
