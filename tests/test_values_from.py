"""
Created on 2026-12-17

@author: wf
"""

import io
import os
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from meta.metamodel import Context

from tests.basetest import Basetest
from yprinciple.smw_targets import FormTarget, SMWTarget
from yprinciple.ypgen import YPGen
from yprinciple.ypgenapp import YPGenServer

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

    def get_markup(self, target_name: str, sidif: str = SIDIF) -> str:
        """
        get the markup of the Task topic for the given target
        """
        context, error, _errMsg = Context.fromSiDIF(sidif, title="Demo")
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

    def run_ypgen(self, dry_run: bool = False):
        """
        run ypgen to file for the Task topic

        Args:
            dry_run(bool): if True keep the default dry run mode

        Returns:
            tuple(int,str,list): exit code, output and the generated files
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            sidif_path = os.path.join(tmp_dir, "demo.sidif")
            with open(sidif_path, "w") as sidif_file:
                sidif_file.write(SIDIF)
            target_path = os.path.join(tmp_dir, "out")
            os.mkdir(target_path)
            cmd = YPGen(config=YPGenServer.get_config(), webserver_cls=YPGenServer)
            argv = ["--sidif", sidif_path, "--context", "Demo"]
            argv += ["--topics", "Task", "--targets", "form", "template"]
            argv += ["-gf", "--targetPath", target_path]
            if not dry_run:
                argv.append("-nd")
            output = io.StringIO()
            with redirect_stderr(output), redirect_stdout(output):
                exit_code = cmd.cmd_main(argv)
            files = sorted(os.listdir(target_path))
        return exit_code, output.getvalue(), files

    def test_link_without_topiclink(self):
        """
        test that isLink without a TopicLink is handled as a plain property

        https://github.com/WolfgangFahl/py-yprinciple-gen/issues/59
        """
        values_from = '"Task" is values_from of it\n'
        sidif = SIDIF.replace(values_from, f"{values_from}true is isLink of it\n")
        self.assertNotEqual(SIDIF, sidif)
        for target_name in ["form", "template"]:
            with self.subTest(target_name=target_name):
                expected = self.get_markup(target_name)
                markup = self.get_markup(target_name, sidif=sidif)
                self.assertEqual(expected, markup)

    def test_exit_code(self):
        """
        test that a failed target leads to a short message and an exit code

        https://github.com/WolfgangFahl/py-yprinciple-gen/issues/59
        """
        exit_code, output, files = self.run_ypgen()
        self.assertEqual(0, exit_code)
        self.assertEqual(["Form:Task.wiki", "Template:Task.wiki"], files)
        self.assertNotIn("DRY-RUN", output)
        self.assertIn("2 elements written, 0 skipped, 0 failed", output)
        with patch.object(FormTarget, "generate", side_effect=ValueError("broken")):
            exit_code, output, files = self.run_ypgen()
        self.assertEqual(5, exit_code)
        self.assertEqual(["Template:Task.wiki"], files)
        self.assertIn("generating Form for Task failed with broken", output)
        self.assertIn("1 elements written, 0 skipped, 1 failed", output)

    def test_dry_run_message(self):
        """
        test that the default dry run mode is visible

        https://github.com/WolfgangFahl/py-yprinciple-gen/issues/50
        """
        exit_code, output, files = self.run_ypgen(dry_run=True)
        self.assertEqual(0, exit_code)
        self.assertEqual([], files)
        self.assertIn("DRY-RUN: nothing will be written", output)
        self.assertIn("0 elements written, 2 skipped (dry-run), 0 failed", output)

    def test_missing_icon(self):
        """
        test that a topic without icon does not lead to a literal None

        https://github.com/WolfgangFahl/py-yprinciple-gen/issues/55
        """
        markup = self.get_markup("concept")
        self.assertIn("|icon=\n|iconUrl=\n", markup)
