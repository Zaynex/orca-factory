"""运行：python3 lean/test_risk_check.py（需要 git）"""
import hashlib, json, pathlib, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent


class RiskCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = pathlib.Path(self.tmp.name) / "r"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write("src/author.ts", "a\n")
        self.write("billing/plan.ts", "".join(f"{i}\n" for i in range(20)))
        self.commit()
        self.git("checkout", "-qb", "work")

    def git(self, *a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a], cwd=self.repo, check=True, capture_output=True)

    def write(self, path, text):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def check(self, code, *extra):
        p = subprocess.run([sys.executable, str(HERE / "risk-check.py"), "--repo", str(self.repo), "--base", "main", "--head", "HEAD",
                            "--config", str(HERE / "factory.example.json"), *extra], capture_output=True)
        out = json.loads(p.stdout.decode("utf-8"))
        self.assertEqual(p.returncode, code, out)
        self.assertEqual(out["level"], "low" if code == 0 else "high")

    def change(self, code, path, text):
        self.write(path, text)
        self.commit()
        self.check(code)

    def test_plain_change_is_low(self): self.change(0, "src/author.ts", "b\n")
    def test_camel_case_auth(self): self.change(10, "src/useAuth.ts", "x\n")
    def test_chinese_path(self): self.change(0, "src/中文 页面.tsx", "x\n")
    def test_sql_in_code(self): self.change(10, "src/q.ts", "drop table users;\n")
    def test_sql_in_docs(self): self.change(0, "README.md", "drop table users;\n")
    def test_added_line_starting_with_plus(self): self.change(10, "src/a.ts", "++ rateLimit = 5\n")
    def test_too_many_lines(self): self.change(10, "src/big.ts", "x\n" * 900)
    def test_lockfile_not_counted(self): self.change(0, "pnpm-lock.yaml", "x\n" * 5000)
    def test_workflow(self): self.change(10, ".github/workflows/ci.yml", "x\n")

    def test_too_many_files(self):
        for i in range(31):
            self.write(f"src/f{i}.ts", "x\n")
        self.commit()
        self.check(10)

    def test_move_out_of_billing(self):
        self.git("mv", "billing/plan.ts", "src/plan.ts")
        self.commit()
        self.check(10)

    def test_empty_diff_is_error(self): self.check(2)

    def test_acceptance_lock(self):
        self.write("src/author.ts", "b\n")
        self.commit()
        f = pathlib.Path(self.tmp.name) / "acceptance.md"
        f.write_bytes(b"v1")
        sha = hashlib.sha256(b"v1").hexdigest()
        self.check(0, "--acceptance", str(f), "--sha256", sha)
        f.write_bytes(b"v2")
        self.check(10, "--acceptance", str(f), "--sha256", sha)
        self.check(2, "--acceptance", str(f))


if __name__ == "__main__":
    unittest.main()
