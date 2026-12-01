"""All settings in one place."""

# USD per million tokens: (input, output). Check current prices before trusting costs.
PRICES = {
    "claude-haiku-4-5-20251001": (1.00, 5.00),
    "claude-sonnet-5-5": (2.00, 10.00),
}

MAX_TURNS = 15         # stop after this many Claude calls
MAX_COST_USD = 0.10    # stop once a run has spent more than this
TRACE_DIR = "traces"   # where run.py and bench.py write flight recordings


def cost_usd(model: str, tokens_in: int, tokens_out: int) -> float:
    """Dollar cost of a number of tokens. Raises if the model has no known price."""
    if model not in PRICES:
        raise ValueError(f"no price for model '{model}': add it to config.PRICES")
    price_in, price_out = PRICES[model]
    return (tokens_in * price_in + tokens_out * price_out) / 1_000_000
