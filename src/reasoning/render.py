"""Render a case as evidence text for a language model.

Two levels of disclosure, used by different experimental conditions:

  raw_evidence()   what EXP-01 sees - the underlying records, no derived
                   features, no baselines. Tests whether a model can diagnose
                   from operational data alone.

  case_signature() a compact form used to build the retrieval index for
                   EXP-02, where similarity rather than structure drives
                   what the model is shown.

Neither discloses the derived label, the stratum, or any deviation score.
"""
from __future__ import annotations

HOURS = list(range(24))
OPEN_H, CLOSE_H = 6, 22


def _hourly_table(sales, stock) -> str:
    rows = ["  hour | sold  | in stock"]
    rows.append("  -----+-------+---------")
    for h in range(OPEN_H, CLOSE_H):
        avail = "no" if int(stock[h]) == 1 else "yes"
        rows.append(f"  {h:>4} | {float(sales[h]):>5.2f} | {avail}")
    return "\n".join(rows)


def raw_evidence(case) -> str:
    """Operational record for one store-product-day. No derived fields."""
    sales = list(case.hours_sale)
    stock = list(case.hours_stock_status)
    sold_total = sum(float(s) for s in sales[OPEN_H:CLOSE_H])
    out_hours = sum(1 for h in range(OPEN_H, CLOSE_H) if int(stock[h]) == 1)

    return f"""STORE RECORD
  store         {case.store_id}
  product       {case.product_id}
  city          {case.city_id}
  date          {case.dt.strftime('%Y-%m-%d (%A)')}
  trading hours 06:00 to 21:00

HOUR BY HOUR
{_hourly_table(sales, stock)}

DAY TOTALS
  units sold              {sold_total:.2f}
  hours with no stock     {out_hours} of 16

CONDITIONS THAT DAY
  discount multiplier     {float(case.discount):.3f}   (1.000 = no discount)
  promotion running       {'yes' if int(case.activity_flag) == 1 else 'no'}
  public holiday          {'yes' if int(case.holiday_flag) == 1 else 'no'}
  rainfall                {float(case.precpt):.2f}
  temperature             {float(case.avg_temperature):.1f}
  humidity                {float(case.avg_humidity):.1f}
  wind                    {float(case.avg_wind_level):.2f}

THIS STORE-PRODUCT NORMALLY
  typical hourly sales    {float(case.own_mean_rate):.3f}
  typical worst day       {float(case.own_p90_oos):.1f} hours without stock

THE DAY BEFORE
  hours without stock     {'unknown' if case.prev_oos_hours != case.prev_oos_hours
                           else f'{float(case.prev_oos_hours):.0f}'}"""


def case_signature(case) -> str:
    """Compact descriptor used for embedding and similarity search.

    Reads `onset` directly rather than re-deriving it from the hourly array,
    because the retrieval pool stores scalars only. Both the pool and the
    evaluation set carry the same precomputed field, so signatures built from
    either are constructed identically.
    """
    onset = int(case.onset)
    return (f"stockout starting hour {onset}; {int(case.oos_hours)} hours without stock; "
            f"discount {float(case.discount):.2f}; "
            f"promotion {'yes' if int(case.activity_flag) else 'no'}; "
            f"rainfall {float(case.precpt):.1f}; "
            f"temperature {float(case.avg_temperature):.0f}; "
            f"weekday {case.dt.strftime('%A')}")


def neighbour_block(neighbours) -> str:
    """Retrieved similar cases with their known causes, for EXP-02."""
    lines = []
    for i, n in enumerate(neighbours, 1):
        lines.append(f"  [{i}] similarity {n['score']:.3f}\n"
                     f"      {n['signature']}\n"
                     f"      recorded cause: {n['label']}\n"
                     f"      recorded chain: {' -> '.join(n['chain'])}")
    return "\n".join(lines)


# ---------------------------------------------------------------- EXP-06
def active_conditions(active: dict) -> str:
    """Render activated node types with HOW STRONGLY each holds.

    This is the information max-weight traversal discards. The graph knows
    that PrecipitationAnomaly raises the odds of a demand surge by 1.12x on
    average; it does not know that rainfall in *this* case is three times the
    threshold while the promotion is a token 5% discount. Supplying the margin
    over threshold is what allows a reader to prefer the locally better
    supported cause over the globally heavier edge.
    """
    lines = []
    for node in sorted(active):
        ev = active[node] or {}
        detail = ""
        if "precpt" in ev and "cut" in ev:
            r = ev["precpt"] / ev["cut"] if ev["cut"] else 0
            detail = (f"rainfall {ev['precpt']:.2f} against a threshold of "
                      f"{ev['cut']:.2f}  ({r:.2f}x)")
        elif "rate_ratio" in ev:
            r = ev["rate_ratio"] / ev["cut"] if ev.get("cut") else 0
            detail = (f"sold {ev['rate_ratio']:.2f}x this store's typical rate, "
                      f"threshold {ev['cut']:.2f}  ({r:.2f}x)")
        elif "freq_7d" in ev:
            detail = (f"out of stock on {100*ev['freq_7d']:.0f}% of the last 7 "
                      f"days, threshold {100*ev['cut']:.0f}%")
        elif "discount" in ev:
            d = ev["discount"]
            detail = (f"discount {d:.2f}"
                      + (f" ({100*(1-d):.0f}% off)" if d < 1 else "")
                      + (", promotion flag set" if ev.get("activity") else ""))
        elif "onset" in ev and "cut" in ev:
            detail = f"emptied at hour {ev['onset']}, threshold hour {ev['cut']:.0f}"
        elif "hours" in ev:
            detail = f"{ev['hours']} hours without stock"
        elif "prev_oos_hours" in ev:
            detail = f"previous day was out of stock for {ev['prev_oos_hours']:.0f} hours"
        else:
            detail = str(ev.get("basis", ""))
        lines.append(f"  {node:<24} {detail}")
    return "\n".join(lines)


def candidate_paths(paths, limit: int = 8) -> str:
    """Render retrieved paths with their edge ids, weights and intervals."""
    out = []
    for i, p in enumerate(paths[:limit], 1):
        out.append(f"  [{i}] combined score {p.score:.3f}   ({p.hops} hops)")
        out.append(f"      {' -> '.join(p.nodes)}")
        for eid in p.edges:
            out.append(f"      {eid}")
        out.append("")
    return "\n".join(out)


def edge_reference(graph, paths, limit: int = 8) -> str:
    """The edge table the model must cite from."""
    used, seen = [], set()
    for p in paths[:limit]:
        for eid in p.edges:
            if eid in seen:
                continue
            seen.add(eid)
            e = next((x for x in graph.edges if x["edge_id"] == eid), None)
            if e:
                used.append(
                    f"  {e['edge_id']}  {e['source']} -> {e['target']:<22}"
                    f" lift {e['weight']:.2f}  95% CI [{e['ci_low']:.2f},"
                    f" {e['ci_high']:.2f}]  n={e['n_support']:,}")
    return "\n".join(used)
