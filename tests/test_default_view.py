"""
Created on 2026-12-09

@author: wf
"""

from meta.metamodel import Context

from tests.basetest import Basetest
from yprinciple.smw_targets import SMWTarget

SIDIF = """Demo isA Context
"Demo" is name of it
Card isA Topic
"Card" is name of it
"Cards" is pluralName of it
"a card" is documentation of it
"Demo" is context of it
"{{Visitenkarte|name={{{name|}}}}}" is defaultView of it
Card_name addsTo it
Card_name isA Property
"name" is name of it
"name" is label of it
"Text" is type of it
1 is index of it
"Card" is topic of it
"""


class TestDefaultView(Basetest):
    """
    test the defaultView of a topic in the generated template
    """

    def test_default_view(self):
        context, error, _errMsg = Context.fromSiDIF(SIDIF, title="Demo")
        self.assertIsNone(error)
        topic = context.topics["Card"]
        self.assertEqual("{{Visitenkarte|name={{{name|}}}}}", topic.defaultView)
        markup = SMWTarget.getSMWTargets()["template"].generate(topic)
        self.assertIn("|wikitable={{{!}} class='wikitable'", markup)
        self.assertIn("|#default={{Visitenkarte|name={{{name|}}}}}", markup)

    def test_without_default_view(self):
        context, error, _errMsg = Context.fromSiDIF(
            SIDIF.replace(
                '"{{Visitenkarte|name={{{name|}}}}}" is defaultView of it\n', ""
            ),
            title="Demo",
        )
        self.assertIsNone(error)
        markup = SMWTarget.getSMWTargets()["template"].generate(context.topics["Card"])
        self.assertNotIn("|wikitable=", markup)
        self.assertIn("|#default={{{!}} class='wikitable'", markup)
