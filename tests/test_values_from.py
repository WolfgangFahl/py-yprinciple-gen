"""
Created on 2026-12-17

@author: wf
"""

from meta.metamodel import Context

from tests.basetest import Basetest
from yprinciple.smw_targets import SMWTarget

SIDIF = """Demo isA Context
"Demo" is name of it
Task isA Topic
"Task" is name of it
"Tasks" is pluralName of it
"Demo" is context of it
Task_parent addsTo it
Task_agents addsTo it
Task_project addsTo it
Task_staff addsTo it
Task_parent isA Property
"parent" is name of it
"parent" is label of it
"Page" is type of it
"dropdown" is inputType of it
"Task" is values_from of it
"Task" is topic of it
Task_agents isA Property
"agents" is name of it
"agents" is label of it
"Page" is type of it
"tokens" is inputType of it
"Agent" is values_from of it
"," is separator of it
"Task" is topic of it
Task_project isA Property
"project" is name of it
"project" is label of it
"Text" is type of it
"combobox" is inputType of it
"property=Project name" is values_from of it
"Task" is topic of it
Task_staff isA Property
"staff" is name of it
"staff" is label of it
"Page" is type of it
"dropdown" is inputType of it
"Category:Staff" is values_from of it
"Task" is topic of it
Team isA Topic
"Team" is name of it
"Teams" is pluralName of it
"Demo" is context of it
Team_name addsTo it
Team_name isA Property
"name" is name of it
"name" is label of it
"Text" is type of it
"Team" is topic of it
Team_has_Tasks isA TopicLink
"Team_has_Tasks" is name of it
"Team" is source of it
"team" is sourceRole of it
false is sourceMultiple of it
"Task" is target of it
"tasks" is targetRole of it
true is targetMultiple of it
"""


class TestValuesFrom(Basetest):
    """
    test values_from and Page link handling of plain properties

    https://github.com/WolfgangFahl/py-yprinciple-gen/issues/58
    """

    def get_markup(self, target_name: str) -> str:
        """
        get the markup of the Task topic for the given target
        """
        context, error, _errMsg = Context.fromSiDIF(SIDIF, title="Demo")
        self.assertIsNone(error)
        target = SMWTarget.getSMWTargets()[target_name]
        markup = target.generate(context.topics["Task"])
        if self.debug:
            print(markup)
        return markup

    def test_form_values_from(self):
        """
        test that the form uses a values from parameter with a suffix
        """
        markup = self.get_markup("form")
        expected_fields = [
            "{{{field|parent|property=Task parent|input type=dropdown|values from concept=Task}}}",
            "{{{field|agents|property=Task agents|input type=tokens|values from concept=Agent|list|delimiter=,}}}",
            "{{{field|project|property=Task project|input type=combobox|values from property=Project name}}}",
            "{{{field|staff|property=Task staff|input type=dropdown|values from category=Staff}}}",
            # TopicLink
            "{{{field|team|property=Task team|input type=dropdown|values from concept=Team}}}",
        ]
        for expected in expected_fields:
            with self.subTest(expected=expected):
                self.assertIn(expected, markup)
        self.assertNotIn("values from=", markup)

    def test_template_page_link(self):
        """
        test that an empty Page value does not lead to an empty link
        """
        markup = self.get_markup("template")
        self.assertIn("{{#if:{{{parent|}}}|→[[{{{parent|}}}]]|}}", markup)
        self.assertNotIn("|}}→[[", markup)
        # separator and TopicLink show the stored values
        for name in ["agents", "team"]:
            self.assertIn("→{{#show: {{FULLPAGENAME}}|?Task " + name + "}}", markup)
