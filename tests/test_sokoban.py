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
            input="0\n" + "\n".join(keys) + "\n", capture_output=True, encoding="utf-8", timeout=10,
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


class LevelTests(unittest.TestCase):
    def test_shortest_paths_in_yjy(self):
        sys.path.insert(0, str(ROOT))
        from solver import solve
        from yjy import Interpreter, Parser
        vm = Interpreter()
        program = Parser((ROOT / "sokoban.yjy").read_text("utf8")).program()
        vm.run([n for n in program if n.kind == "fn"])
        for level, length in enumerate((29, 40, 59), 1):
            with self.subTest(level=level):
                name = f"level{level}"
                board = vm.call(name, [], vm.functions[name][1][0])
                search = solve(board, board["start"])
                with self.assertRaises(StopIteration) as result:
                    while True:
                        next(search)
                path = result.exception.value
                self.assertEqual(len(path), length)
                game = subprocess.run(
                    [sys.executable, "-B", "yjy.py", "sokoban.yjy"], cwd=ROOT,
                    input=str(level) + "\n" + "\n".join(path) + "\n",
                    capture_output=True, encoding="utf-8", timeout=30)
                self.assertEqual(game.returncode, 0, game.stderr)
                self.assertIn("全部箱子到位", game.stdout)
                self.assertNotIn("前方受阻", game.stdout)


if __name__ == "__main__":
    unittest.main()
