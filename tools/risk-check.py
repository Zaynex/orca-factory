#!/usr/bin/env python3
"""按实际 diff 判断风险。输出 JSON。退出码：0=low，10=high，2=出错（按 high 处理）。只读，不改仓库。

它是合并前的最低门槛，不代替审核：low 只表示没命中已配置的规则。
"""
import argparse, fnmatch, hashlib, json, re, subprocess, sys


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo, "-c", "core.quotepath=off", *args], capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8", "replace").strip() or "git 失败")
    return p.stdout.decode("utf-8", "replace")


def words(path):
    path = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", path)
    path = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", path)
    return {w.lower() for w in re.split(r"[^A-Za-z0-9]+", path) if w}


def match(path, globs):
    return any(fnmatch.fnmatchcase(path, g) for g in globs)


def changed(repo, rng):
    """返回 [(路径列表, 增删行数)]；重命名同时检查新旧路径。"""
    out, parts, i = [], git(repo, "diff", "--numstat", "-z", "-M", rng).split("\0"), 0
    while i < len(parts) and parts[i]:
        add, rem, path = parts[i].split("\t", 2)
        n = sum(int(x) for x in (add, rem) if x != "-")
        if path:
            out.append(([path], n)); i += 1
        else:
            out.append(([parts[i + 1], parts[i + 2]], n)); i += 3
    return out


def main():
    a = argparse.ArgumentParser()
    for f in ("repo", "base", "head", "rules"):
        a.add_argument("--" + f, required=True)
    a.add_argument("--acceptance"); a.add_argument("--sha256")
    o = a.parse_args()
    if bool(o.acceptance) != bool(o.sha256):
        raise RuntimeError("--acceptance 和 --sha256 要一起给")
    with open(o.rules, encoding="utf-8") as fh:
        r = json.load(fh)
    warnings = [f"没有配置路径，查不出：{k}" for k, v in r["path_globs"].items() if not v]
    head = git(o.repo, "rev-parse", "--verify", o.head + "^{commit}").strip()
    rng = f"{o.base}...{head}"
    files, reasons = changed(o.repo, rng), []
    if not files:
        raise RuntimeError("diff 为空，检查 base 和 head")

    for paths, _ in files:
        for p in paths:
            w = words(p)
            reasons += [f"{k}：{p}" for k, v in r["path_words"].items() if w & set(v)]
            reasons += [f"{k}：{p}" for k, v in r["path_globs"].items() if match(p, v)]

    for p in git(o.repo, "diff", "--name-only", "-z", "-M", "--diff-filter=D", rng).split("\0"):
        if p:
            reasons += [f"{k}：{p}" for k, v in r["deleted_globs"].items() if match(p, v)]

    comp = lambda key: {k: [re.compile(x, re.I) for x in v] for k, v in r[key].items()}
    added, touched = comp("added_line_regex"), comp("changed_line_regex")
    for paths, _ in files:
        p = paths[-1]
        if match(p, r["content_ignore_globs"]):
            continue
        body, in_hunk = git(o.repo, "diff", "-U0", "-M", rng, "--", *[":(literal)" + x for x in paths]), False
        for line in body.splitlines():
            if line.startswith("@@"):
                in_hunk = True
            elif line.startswith("diff --git"):
                in_hunk = False
            elif in_hunk and line[:1] in ("+", "-"):
                rules = [*added.items(), *touched.items()] if line[0] == "+" else touched.items()
                reasons += [f"{k}：{p}：{line[0]} {line[1:].strip()[:80]}" for k, v in rules if any(x.search(line[1:]) for x in v)]

    sized = [(p, n) for p, n in files if not match(p[-1], r["size_ignore_globs"])]
    lines = sum(n for _, n in sized)
    if len(sized) > r["max_files"]:
        reasons.append(f"改动文件过多：{len(sized)}")
    if lines > r["max_lines"]:
        reasons.append(f"改动行数过多：{lines}")
    if o.acceptance:
        with open(o.acceptance, "rb") as fh:
            if hashlib.sha256(fh.read()).hexdigest() != o.sha256.lower():
                reasons.append("验收文件和锁定时不一致")

    reasons = list(dict.fromkeys(reasons))
    print(json.dumps({"level": "high" if reasons else "low", "head": head, "files": len(files), "lines": lines, "reasons": reasons, "warnings": warnings}, ensure_ascii=False, indent=2))
    return 10 if reasons else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(json.dumps({"level": "high", "error": str(e)}, ensure_ascii=False))
        sys.exit(2)
