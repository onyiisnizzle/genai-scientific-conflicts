"""Central configuration: paths, model settings and the list of paper pairs."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
PAIRS_DIR = DATA_DIR / "pairs"
GOLD_DIR = DATA_DIR / "gold"
EXAMPLES_DIR = DATA_DIR / "examples"
PROMPTS_DIR = ROOT / "prompts"
OUTPUTS_DIR = ROOT / "outputs" / "a1"
RESULTS_DIR = ROOT / "results"

# Model settings. Override in .env (GEMINI_MODEL=...) without touching code.
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.7-flash")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0"))

# pair_id -> folder under data/pairs/. The pair_id matches the gold-label file name.
PAIRS = {
    "chukwudi-pair1": "pair1_masks",
    "chukwudi-pair2": "pair2_attention",
    "chukwudi-pair3": "pair3_debt",
}

# Strategy name -> prompt template file under prompts/.
STRATEGIES = {
    "zero_shot": "zero_shot.txt",
    "few_shot": "few_shot.txt",
    "structured_cot": "structured_cot.txt",
}

# Worked example used by the few-shot strategy (deliberately NOT one of the test pairs).
FEW_SHOT_EXAMPLE = "insects"
