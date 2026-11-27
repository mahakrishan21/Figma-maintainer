"""Responsive builds ask which tablet and mobile sizes (industry-standard options) unless the prompt or the client SOP
sets them; the prompt hook also states the model for the job's weight."""
import unittest

from tests.helpers import ROOT, context, run, temp_home

URL = "https://www.figma.com/design/jUau2sA38TBr0R2HjR75HE/x?node-id=4130-10458"


def ctx(prompt):
    td, home = temp_home()
    try:
        return context(run("image_gate.py", {"prompt": prompt, "transcript_path": ""}, home)[0])
    finally:
        td.cleanup()


class Sizes(unittest.TestCase):
    def test_asks_tablet_and_mobile_sizes(self):
        for p in (f"/figma-maintainer:make-responsive {URL}", f"Use figma-maintainer: make it responsive {URL}",
                  f"Use figma-maintainer: create the mobile and tablet versions of {URL}"):
            c = ctx(p)
            self.assertIn("Include a tablet version of this design?", c, p)
            for opt in ("Tablet 768 portrait (Recommended)", "768 + 1024 landscape", "No tablet",
                        "390: iPhone 12–16 (Recommended)", "375:", "360:", "430:", "multiSelect"):
                self.assertIn(opt, c, opt)
            self.assertIn("no model override (its own Opus)", c); self.assertNotIn("model 'fable'", c)

    def test_named_sizes_skip_the_question(self):
        c = ctx(f"Use figma-maintainer: create mobile 375 and tablet 768 versions of {URL}")
        self.assertIn("names the width(s)", c); self.assertNotIn("Include a tablet version", c)

    def test_client_sop_breakpoints_are_used(self):
        c = ctx("Use figma-maintainer: Digital Drive make responsive versions of the home page")
        self.assertIn("client SOP sets the breakpoints", c); self.assertIn("368", c); self.assertNotIn("Include a tablet version", c)

    def test_edits_that_mention_mobile_dont_ask(self):
        c = ctx(f"Use figma-maintainer: fix the mobile menu text on {URL}, no new images")
        self.assertNotIn("RESPONSIVE SIZES", c)
        self.assertIn("'sonnet' if the job is only plain text edits", c)

    def test_command_and_skill(self):
        cmd = (ROOT / "commands" / "make-responsive.md").read_text()
        for s in ("Include a tablet version of this design?", "Which mobile size(s)? Pick 1–3", "430", "360", "375", "no `model` override"):
            self.assertIn(s, cmd)
        sk = (ROOT / "skills" / "responsive-from-desktop" / "SKILL.md").read_text()
        self.assertIn("Several mobile widths", sk); self.assertIn("Mobile <width>", sk)


if __name__ == "__main__":
    unittest.main()
