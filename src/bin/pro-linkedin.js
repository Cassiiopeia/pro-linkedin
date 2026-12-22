#!/usr/bin/env node
"use strict";
const { spawnSync } = require("child_process");
const path = require("path");

// 버전 원본은 package.json 하나 (#34)
if (["--version", "-V"].includes(process.argv[2])) {
  console.log(`pro-linkedin ${require("../../package.json").version}`);
  process.exit(0);
}

const script = path.join(__dirname, "..", "..", "skills", "pro-linkedin", "scripts", "linkedin_cli.py");
for (const python of process.platform === "win32" ? ["python", "py", "python3"] : ["python3", "python"]) {
  const probe = spawnSync(python, ["-c", "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"]);
  if (probe.status === 0) {
    // 안내 문구가 파이썬 파일 경로 대신 설치한 명령 이름을 쓰게 함 (#257)
    const env = { ...process.env, PRO_LINKEDIN_COMMAND: "pro-linkedin" };
    const run = spawnSync(python, [script, ...process.argv.slice(2)], { stdio: "inherit", env });
    process.exit(run.status === null ? 1 : run.status);
  }
}
console.log(JSON.stringify({ ok: false, code: "python_not_found", summary: "install Python 3.9 or newer", next: null }));
process.exit(1);
