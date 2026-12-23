"""运行：python3 tools/test_risk_check.py（需要 git）"""
import hashlib, json, pathlib, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
RULES = HERE.parent / "config" / "risk-rules.example.json"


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
                            "--rules", str(RULES), *extra], capture_output=True)
        out = json.loads(p.stdout.decode("utf-8"))
        self.assertEqual(p.returncode, code, out)
        self.assertEqual(out["level"], "low" if code == 0 else "high")
        return out

    def change(self, code, path, text):
        self.write(path, text)
        self.commit()
        return self.check(code)

    def test_plain_change_is_low(self): self.change(0, "src/author.ts", "b\n")
    def test_camel_case_auth(self): self.change(10, "src/useAuth.ts", "x\n")
    def test_chinese_path(self): self.change(0, "src/中文 页面.tsx", "x\n")
    def test_sql_in_code(self): self.change(10, "src/q.ts", "drop table users;\n")
    def test_sql_in_python_test(self): self.change(0, "src/test_q.py", "drop table users\n")
    def test_sql_in_docs(self): self.change(0, "README.md", "drop table users;\n")
    def test_added_line_starting_with_plus(self): self.change(10, "src/a.ts", "++ rateLimit = 5\n")
    def test_too_many_lines(self): self.change(10, "src/big.ts", "x\n" * 900)
    def test_dependency_manifest(self): self.change(10, "package.json", "{}\n")
    def test_agent_rules(self): self.change(10, ".claude/settings.json", "{}\n")

    def test_lockfile_flagged_but_not_counted(self):
        out = self.change(10, "pnpm-lock.yaml", "x\n" * 5000)
        self.assertEqual(out["reasons"], ["依赖：pnpm-lock.yaml"])

    def test_removed_guards(self):
        self.write("src/api.ts", "requireAuth(req)\nrateLimit(5)\nok()\n")
        self.commit()
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "work")
        self.git("checkout", "-qb", "work2")
        out = self.change(10, "src/api.ts", "ok()\n")
        self.assertEqual(len(out["reasons"]), 2)

    def test_removed_sql_is_low(self):
        self.write("src/q.ts", "drop table users;\nok\n")
        self.commit()
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "work")
        self.git("checkout", "-qb", "work2")
        self.change(0, "src/q.ts", "ok\n")

    def test_deleted_test_file(self):
        self.write("src/a.test.ts", "x\n")
        self.commit()
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "work")
        self.git("checkout", "-qb", "work2")
        self.git("rm", "-q", "src/a.test.ts")
        self.commit()
        self.check(10)

    def test_empty_hot_paths_warns(self):
        self.assertTrue(any("高并发" in w for w in self.change(0, "src/author.ts", "b\n")["warnings"]))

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
