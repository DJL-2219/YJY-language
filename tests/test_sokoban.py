"""Exercise the game through the same terminal interface as the player."""
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
START = ["#######", "#     #", "# @$ .#", "#  $ .#", "#     #", "#######"]


class SokobanTests(unittest.TestCase):
    def play(self, keys):
        result = subprocess.run(
            [sys.executable, "-B", "yjy.py", "sokoban.yjy"], cwd=ROOT,
            input="\n".join(keys) + "\n", capture_output=True, encoding="utf-8", timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        rows = [line for line in result.stdout.splitlines() if line.startswith("#") and line.endswith("#")]
        self.assertEqual(len(rows) % 6, 0)
        frames = [rows[i:i+6] for i in range(0, len(rows), 6)]
        self.assertEqual(frames[0], START)
        return frames, result.stdout

    def test_win_only_after_both_boxes_arrive(self):
        frames, output = self.play("DDaasdd")
        self.assertEqual(len(frames), 8)
        self.assertEqual(frames[2][2:4], ["#   @*#", "#  $ .#"])
        self.assertEqual(frames[-1][2:4], ["#    *#", "#   @*#"])
        self.assertTrue(output.endswith("全部箱子到位，通关！\n"))

    def test_walk_push_undo_twice(self):
        frames, _ = self.play("sduuq")
        self.assertEqual(frames[2][3], "#  @$.#")
        self.assertEqual(frames[3], frames[1])
        self.assertEqual(frames[4], START)

    def test_obstructions_do_not_enter_history(self):
        for moves in ["ww", "wds", "ddd"]:  # wall, adjacent boxes, box against wall
            with self.subTest(moves=moves):
                frames, output = self.play(moves + "uq")
                self.assertEqual(output.count("前方受阻"), 1)
                self.assertEqual(frames[-2], frames[-3])
                self.assertEqual(frames[-1], frames[-4])

    def test_reset_and_invalid_input(self):
        frames, output = self.play("d?uDRUQ")
        self.assertEqual(frames[1], frames[2])
        self.assertEqual(frames[3], START)
        self.assertEqual(frames[-2:], [START, START])
        self.assertIn("无效指令", output)
        self.assertIn("没有可撤销", output)

    def test_goal_survives_player_crossing(self):
        frames, _ = self.play("wdddsaq")
        self.assertEqual(frames[-2][2], "#  $ +#")
        self.assertEqual(frames[-1][2], "#  $@.#")


if __name__ == "__main__":
    unittest.main()
