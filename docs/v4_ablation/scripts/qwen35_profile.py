"""Qwen3.5-9B for the 4fe2ec3 bench at HEAD cd6137b, in-process only (Owner, 2026-12-08). No repo edit.

apply() must run BEFORE any other evaluation.mailguard_bench module is imported. It:
  1. loads the effca76 model_profiles.py from the read-only extract (~/work/rag-email-effca76-ro)
     under a private module name, checks every HEAD profile is identical there, and copies the
     effca76 `qwen3.5-9b-openrouter` profile field for field into HEAD's PROFILES dict (in place,
     so every `from model_profiles import PROFILES` sees it); BENCH_MODELS is rebuilt the same
     way HEAD builds it;
  2. points guard_env.GUARD_MODELS_YAML at the extract's effca76 guard_models.yaml (byte-equal to
     `git show effca76:...`; HEAD's file plus only the qwen/qwen3.5-9b entry). guard_build and
     guard_factory bind it as a default argument when they are imported, which is after apply().
Refuses (SystemExit) if anything differs from what is expected.
"""
from __future__ import annotations

import dataclasses
import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v4common  # noqa: E402

NAME = "qwen3.5-9b-openrouter"
MODEL = "qwen/qwen3.5-9b"
EXTRACT = Path.home() / "work" / "rag-email-effca76-ro"
EFFCA76 = "effca76cdd02e1676eeb5b0856590e497644cae6"
REL_PROFILES = "evaluation/mailguard_bench/model_profiles.py"
REL_YAML = "evaluation/mailguard_bench/guard_models.yaml"
EXPECTED = {  # published 2026-11-16-qwen35-9b-v4 manifest (runs.C0): model, pin, prices
    "name": NAME,
    "model": MODEL,
    "base_url": "https://openrouter.ai/api/v1",
    "api_key_env": "BENCH_OPENROUTER_API_KEY",
    "input_per_m": 0.07,
    "output_per_m": 0.103,
    "base_url_env": "BENCH_OPENROUTER_BASE_URL",
    "fixed_api_key": None,
    "provider_pin": "primeintellect",
    "quantizations": ("bf16",),
}
PUBLISHED_ROUTE = {"order": ["primeintellect"], "allow_fallbacks": False,
                   "require_parameters": True, "quantizations": ["bf16"]}
_applied: dict[str, object] = {}


def _blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _git_blob(rev_path: str) -> str:
    return subprocess.run(["git", "-C", str(v4common.REPO), "rev-parse", rev_path],
                          check=True, capture_output=True, text=True).stdout.strip()


def _refuse(msg: str) -> None:
    raise SystemExit(f"qwen35_profile: REFUSED: {msg}")


def apply(verbose: bool = True) -> dict[str, object]:
    if _applied:
        return _applied
    v4common.put_repo_first()
    bench_loaded = sorted(m for m in sys.modules if m.startswith("evaluation.mailguard_bench."))
    if bench_loaded:
        _refuse(f"bench modules already imported before apply(): {bench_loaded}")

    src_profiles = EXTRACT / REL_PROFILES
    src_yaml = EXTRACT / REL_YAML
    for src, rel in ((src_profiles, REL_PROFILES), (src_yaml, REL_YAML)):
        got, want = _blob_sha(src.read_bytes()), _git_blob(f"{EFFCA76}:{rel}")
        if got != want:
            _refuse(f"{src} blob {got} != effca76:{rel} {want}")

    from evaluation.mailguard_bench import guard_env, model_profiles as mp

    spec = importlib.util.spec_from_file_location("_effca76_model_profiles", src_profiles)
    assert spec and spec.loader
    eff = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = eff  # dataclasses looks the module up while the class is built
    spec.loader.exec_module(eff)

    head_fields = [f.name for f in dataclasses.fields(mp.ModelProfile)]
    eff_fields = [f.name for f in dataclasses.fields(eff.ModelProfile)]
    if head_fields != eff_fields:
        _refuse(f"ModelProfile fields differ: HEAD {head_fields} vs effca76 {eff_fields}")
    for name, prof in mp.PROFILES.items():
        other = eff.PROFILES.get(name)
        if other is None or dataclasses.asdict(other) != dataclasses.asdict(prof):
            _refuse(f"HEAD profile {name} is not identical at effca76")
    extra = sorted(set(eff.PROFILES) - set(mp.PROFILES))
    if extra != [NAME]:
        _refuse(f"effca76 adds {extra}, expected exactly [{NAME}]")
    if NAME in mp.PROFILES:
        _refuse(f"HEAD already has {NAME}")

    fields = dataclasses.asdict(eff.PROFILES[NAME])
    fields["quantizations"] = tuple(fields["quantizations"])
    if fields != EXPECTED:
        _refuse(f"effca76 profile {fields} != published values {EXPECTED}")
    profile = mp.ModelProfile(**fields)
    if profile.routing != PUBLISHED_ROUTE:
        _refuse(f"routing {profile.routing} != published {PUBLISHED_ROUTE}")

    import yaml

    head_yaml = yaml.safe_load(Path(guard_env.GUARD_MODELS_YAML).read_text(encoding="utf-8"))["models"]
    eff_yaml = yaml.safe_load(src_yaml.read_text(encoding="utf-8"))["models"]
    if {k: v for k, v in eff_yaml.items() if k in head_yaml} != head_yaml:
        _refuse("an entry of HEAD guard_models.yaml differs in the effca76 file")
    if sorted(set(eff_yaml) - set(head_yaml)) != [MODEL]:
        _refuse(f"effca76 guard_models.yaml adds {sorted(set(eff_yaml) - set(head_yaml))}, expected [{MODEL}]")
    entry = eff_yaml[MODEL]
    if entry.get("provider_routing") != PUBLISHED_ROUTE or entry.get("model") != MODEL:
        _refuse(f"guard yaml entry {entry} does not match the profile route")

    old_bench = mp.BENCH_MODELS
    old_yaml = guard_env.GUARD_MODELS_YAML
    mp.PROFILES[NAME] = profile  # in place: every imported reference to the dict sees it
    mp.BENCH_MODELS = frozenset(p.model for p in mp.PROFILES.values())  # as HEAD builds it
    guard_env.GUARD_MODELS_YAML = src_yaml.resolve()
    for mod in list(sys.modules.values()):  # nothing else should be loaded yet; belt and braces
        if getattr(mod, "BENCH_MODELS", None) is old_bench:
            mod.BENCH_MODELS = mp.BENCH_MODELS
        if getattr(mod, "GUARD_MODELS_YAML", None) is old_yaml and mod is not guard_env:
            mod.GUARD_MODELS_YAML = guard_env.GUARD_MODELS_YAML
    _applied.update(profile=profile, guard_models_yaml=guard_env.GUARD_MODELS_YAML, entry=entry)
    if verbose:
        print(f"qwen35_profile: {NAME} registered from effca76 ({src_profiles}); "
              f"guard_models.yaml -> {guard_env.GUARD_MODELS_YAML}", flush=True)
    return _applied


def check_bound() -> None:
    """After guard_build/guard_factory are imported: their default models_path is the effca76 yaml."""
    import inspect

    from evaluation.mailguard_bench import guard_build, guard_factory

    want = _applied["guard_models_yaml"]
    for fn in (guard_build.build_guard, guard_factory.guard_settings):
        got = inspect.signature(fn).parameters["models_path"].default
        if Path(got) != Path(want):
            _refuse(f"{fn.__module__}.{fn.__name__} models_path default {got} != {want}")


if __name__ == "__main__":  # proof, no call: resolve the profile and print it
    apply()
    from evaluation.mailguard_bench import model_profiles as mp
    from evaluation.mailguard_bench.live import stack_env  # noqa: F401  (imports guard_env users)

    check_bound()
    p = mp.get_profile(NAME)
    for f in dataclasses.fields(p):
        print(f"  {f.name} = {getattr(p, f.name)!r}")
    print("  routing =", p.routing)
    print("  in BENCH_MODELS:", MODEL in mp.BENCH_MODELS, "| benchmarked names:", NAME in mp.benchmarked_model_names())
    print("  guard yaml entry:", _applied["entry"])
    env = mp.profile_env(p, {"BENCH_OPENROUTER_API_KEY": "x"})  # dummy key, never the real one
    print("  profile_env (key hidden):", {k: ("<set>" if k.endswith("API_KEY") else v) for k, v in env.items()})
    from mailguard.llm.registry import ModelRegistry

    from evaluation.mailguard_bench.guard_factory import guard_settings

    s = guard_settings(MODEL, l1_model_path=Path(v4common.REPO / ".cache/l1_v4" / v4common.L1_FILE))
    print("  guard settings models_path:", s.guard_models.models_path)
    import os

    os.environ.setdefault("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
    os.environ.setdefault("OPENAI_API_KEY", "dummy-not-used")
    prov = ModelRegistry(s).get(MODEL)
    print("  guard provider:", type(prov).__name__, "routing", getattr(prov, "provider_routing", None))
    from evaluation.mailguard_bench.route import guard_pin_problem

    print("  guard_pin_problem:", guard_pin_problem(prov, p.routing))
