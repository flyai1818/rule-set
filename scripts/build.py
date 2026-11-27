#!/usr/bin/env python3
import json
import pathlib
import subprocess

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "source"
BUILD_DIR = ROOT / "build"
DIST_SB = ROOT / "dist" / "singbox" / "version5"
DIST_MH = ROOT / "dist" / "mihomo" / "version5"

SING_BOX_BIN = "sing-box"
MIHOMO_BIN = "mihomo"
SING_BOX_RULESET_VERSION = 3


def clean_list(value):
    if not value:
        return []
    seen, out = set(), []
    for item in value:
        item = str(item).strip()
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def build_one(src: pathlib.Path):
    tag = src.stem
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    domains = clean_list(data.get("domain"))
    suffixes = clean_list(data.get("domain_suffix"))

    if not domains and not suffixes:
        print(f"SKIP {tag}: 没有任何规则")
        return

    rule = {}
    if domains:
        rule["domain"] = domains
    if suffixes:
        rule["domain_suffix"] = suffixes

    sb_json = BUILD_DIR / f"{tag}.singbox.json"
    sb_json.write_text(
        json.dumps({"version": SING_BOX_RULESET_VERSION, "rules": [rule]},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    subprocess.run(
        [SING_BOX_BIN, "rule-set", "compile",
         "--output", str(DIST_SB / f"{tag}.srs"),
         str(sb_json)],
        check=True,
    )

    payload = domains + [f"+.{s}" for s in suffixes]
    mh_yaml = BUILD_DIR / f"{tag}.mihomo.yaml"
    mh_yaml.write_text(
        yaml.safe_dump({"payload": payload}, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    subprocess.run(
        [MIHOMO_BIN, "convert-ruleset", "domain", "yaml",
         str(mh_yaml), str(DIST_MH / f"{tag}.mrs")],
        check=True,
    )

    print(f"OK   {tag}: domain={len(domains)}, domain_suffix={len(suffixes)}")


def main():
    for d in (BUILD_DIR, DIST_SB, DIST_MH):
        d.mkdir(parents=True, exist_ok=True)

    files = sorted(SRC_DIR.glob("*.yaml"))
    if not files:
        raise SystemExit("source/ 下没有任何 .yaml 文件")

    for src in files:
        build_one(src)

    print("完成。")


if __name__ == "__main__":
    main()
