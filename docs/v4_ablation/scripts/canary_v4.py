"""The OpenRouter canary with the effca76 module text (read-only extract) on HEAD's libraries.

4fe2ec3's canary fails every call since OpenRouter gzip-encodes responses ("Error -3 while
decompressing data", its capture transport passes Content-Encoding on after decoding). effca76's
openrouter_canary.py differs from HEAD's only by that fix and the reasoning-token check (ADR-0021)
plus docstring lines (`git diff HEAD effca76 -- ...openrouter_canary.py`). It imports only HEAD
modules (guard_env, model_profiles, packages.llm).
    canary_v4.py [--qwen35] --model-profile P
"""
import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v4common  # noqa: E402

argv = sys.argv[1:]
if "--qwen35" in argv:
    argv.remove("--qwen35")
    import qwen35_profile

    qwen35_profile.apply()
v4common.put_repo_first()
REL = "evaluation/mailguard_bench/openrouter_canary.py"
src = Path.home() / "work/rag-email-effca76-ro" / REL
data = src.read_bytes()
blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
want = subprocess.run(["git", "-C", str(v4common.REPO), "rev-parse", f"effca76:{REL}"],
                      check=True, capture_output=True, text=True).stdout.strip()
if blob != want:
    raise SystemExit(f"canary_v4: {src} blob {blob} != effca76 {want}")
spec = importlib.util.spec_from_file_location("evaluation.mailguard_bench.openrouter_canary_effca76", src)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod  # dataclasses looks the module up while the class is built
spec.loader.exec_module(mod)
print(f"canary_v4: effca76 canary text ({src}, blob {blob[:8]}), routed profiles {mod.ROUTED_PROFILES}", flush=True)
sys.exit(mod.main(argv))
