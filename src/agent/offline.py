"""Tool selection without an LLM: keyword intent routing over the same toolbox."""
import re

from src.agent.parser import Parsed, parse, priority_spec
from src.models.schemas import SearchFilters
from src.tools.toolbox import Toolbox

HELP = ("I can search, recommend, compare, check stock, summarise reviews and answer questions about products. "
        "Try: \"Recommend a laptop under ₹60,000\".")


def _active(f: SearchFilters) -> str:
    parts = [f.category] if f.category else []
    parts += [f"brand {', '.join(f.brands)}"] if f.brands else []
    parts += [f"not {', '.join(f.exclude_brands)}"] if f.exclude_brands else []
    parts += [f"from ₹{f.min_price:,.0f}"] if f.min_price is not None else []
    parts += [f"up to ₹{f.max_price:,.0f}"] if f.max_price is not None else []
    parts += [f"rating {f.min_rating}+"] if f.min_rating is not None else []
    parts += [f"{s.key.replace('_', ' ')} {s.op} {s.value:g}" if isinstance(s.value, float)
              else f"{s.key.replace('_', ' ')}: {s.value}" for s in f.specs]
    parts += ["in stock"] if f.in_stock else []
    return "; ".join(parts) or "none"


def _listing(products: list[dict], intro: str, key: str | None = None) -> str:
    lines = [intro]
    for i, p in enumerate(products, 1):
        rating = f"{p['rating']}/5" if p["rating"] else "no reviews"
        lines.append(f"{i}. **{p['name']}**: ₹{p['price']:,.0f}, {rating}, {p['stock']}" + (f", {key.replace('_', ' ')} {p['specs'][key]}" if key in p["specs"] else ""))
    return "\n".join(lines)


def _merge(old: SearchFilters, new: SearchFilters) -> SearchFilters:
    """Keep earlier requirements unless this message replaces them or changes category."""
    if new.category and old.category and new.category != old.category:
        return new
    merged = old.model_copy(deep=True)
    for name in ("category", "brands", "exclude_brands", "min_price", "max_price", "min_rating"):
        value = getattr(new, name)
        if value not in (None, []):
            setattr(merged, name, value)
    merged.in_stock = merged.in_stock or new.in_stock
    merged.specs = list({s.key: s for s in merged.specs + new.specs}.values())
    return merged


def _references(box: Toolbox, p: Parsed, text: str) -> list[int]:
    session = box.session
    if p.codes:
        return box.resolve(p.codes)
    if p.ordinals:
        return [session.last_ids[i] for i in p.ordinals if i < len(session.last_ids)]
    if re.search(r"\b(them|these|those|all)\b", text):
        return session.last_ids
    if re.search(r"\b(it|its|this|that)\b", text):
        focus = session.focus_id or (session.last_ids[0] if session.last_ids else None)
        return [focus] if focus else []
    return []


def respond(box: Toolbox, message: str) -> str:
    session = box.session
    p = parse(message, box.repo.brands())
    text = message.lower().strip()
    if re.fullmatch(r"(hi|hello|hey|thanks|thank you|help)[!. ]*", text):
        return HELP
    if re.search(r"\b(start over|reset|forget (that|everything))\b", text):
        session.filters, session.requirement, session.last_ids, session.focus_id = SearchFilters(), "", [], None
        return "Done. I've cleared your previous requirements."
    if re.search(r"\b(any price|no (budget|price limit))\b", text):
        session.filters.min_price = session.filters.max_price = None
    if re.search(r"\bany brand\b", text):
        session.filters.brands, session.filters.exclude_brands = [], []

    unknown = [c for c in p.codes if not box.resolve([c])]
    if unknown:
        return f"I couldn't find {', '.join(unknown)} in the database."
    refs = _references(box, p, text)
    if p.ordinals and not p.codes and not refs:
        return f"I only have {len(session.last_ids)} products from the last list. Which one do you mean?"
    if len(refs) == 1:
        session.focus_id = refs[0]

    if re.search(r"\b(compare|versus|vs\.?|difference between)\b", text):
        ids = refs if len(refs) >= 2 else session.last_ids[:3]
        result = box.compare_products(ids)
        if "error" in result:
            return "Tell me which two products to compare, for example \"compare LAP-001 and LAP-002\"."
        rated = [c for c in result["comparison"] if c["Value score"] != "n/a"]
        verdict = f" Best value by rating for price: **{max(rated, key=lambda c: c['Value score'])['Product']}**." \
            if rated else ""
        return "Here is the comparison, using database values." + verdict

    if re.search(r"\breviews?\b|people say|customers? (say|think)|complaints?|feedback", text):
        ids = refs or ([session.focus_id] if session.focus_id else session.last_ids[:1])
        if not ids:
            return "Which product's reviews would you like? Give me a code such as LAP-001."
        r = box.analyze_reviews(ids[0])
        if "note" in r:
            return f"{r['name']}: {r['note']}"
        good = "; ".join(f"{k} ({v})" for k, v in r["praise"].items()) or "nothing recurring"
        bad = "; ".join(f"{k} ({v})" for k, v in r["complaints"].items()) or "nothing recurring"
        return (f"**{r['name']}**: {r['average']}/5 from {r['count']} reviews.\n\n"
                f"- Praised: {good}\n- Criticised: {bad}")

    fresh = p.filters.category is not None
    if refs and not fresh and re.search(r"\b(stock|available|availability|how many|units)\b", text):
        lines = []
        for row in box.check_inventory(refs)["inventory"]:
            places = ", ".join(f"{w}: {q}" for w, q in row["by_warehouse"].items() if q) or "none"
            lines.append(f"**{row['name']}**: {row['available']} available ({places}).")
        return "\n\n".join(lines)

    cheaper = re.search(r"\b(cheaper|less expensive|lower[\s-]priced|more affordable)\b", text) \
        and p.filters.max_price is None
    if cheaper and session.last_ids:
        shown = box.repo.get([session.focus_id] if session.focus_id in refs else session.last_ids)
        ceiling = min(x.price for x in shown)
        base = _merge(session.filters, p.filters)
        filters = base.model_copy(update={"max_price": ceiling - 1, "min_price": None,
                                          "category": base.category or shown[0].category})
        result = box.recommend_products(session.requirement or message, filters)
        session.filters = base  # the temporary price ceiling is not a new requirement
        if not result["products"]:
            return f"I found nothing cheaper than ₹{ceiling:,.0f} that meets your other requirements."
        return _listing(result["products"], f"Options below ₹{ceiling:,.0f}, keeping your other requirements:")

    # "Which one has the best battery?" -> rank what is already on screen.
    if session.last_ids and not fresh and re.search(r"\bwhich\b|\bof (these|them|those)\b", text):
        shown = box.repo.get(session.last_ids)
        spec = p.priority and priority_spec(p.priority, shown[0].category)
        if spec:
            key, higher = spec
            have = [x for x in shown if key in x.specs]
            ranked = sorted(have, key=lambda x: float(x.specs[key].split()[0]), reverse=higher)
            box.compare_products([x.id for x in ranked])
            session.focus_id = ranked[0].id
            values = "\n".join(f"- {x.name}: {x.specs[key]} (₹{x.price:,.0f})" for x in ranked)
            return f"**{ranked[0].name}** is best on {key.replace('_', ' ')}.\n\n{values}"
        if p.sort in ("price_asc", "rating"):
            best = min(shown, key=lambda x: x.price) if p.sort == "price_asc" \
                else max(shown, key=lambda x: (x.rating or 0, x.review_count))
            session.focus_id = best.id
            box.remember([best])
            box.turn.tools_used.append("product_comparison")
            return f"**{best.name}**: ₹{best.price:,.0f}, rating {best.rating or 'not available'}."

    if refs and not fresh:
        return box.answer_question(message, refs)["answer"]

    if not fresh and p.filters == SearchFilters() and re.search(r"\b(do you (sell|have|stock)|price of|how much is)\b", text):
        return f"I couldn't find that in the catalogue. I have: {', '.join(box.repo.categories())}."

    filters = _merge(session.filters, p.filters)
    if filters == SearchFilters() and not fresh:
        if re.match(r"(what|which|how|does|is|are|can|why)\b", text):
            return box.answer_question(message)["answer"]
    follow_up = not fresh and bool(session.requirement)
    requirement = f"{session.requirement} {message}".strip() if follow_up else message
    session.focus_id = None
    priority = p.priority and priority_spec(p.priority, filters.category)
    if p.sort and p.sort != "relevance":
        result = box.search_products(filters, p.sort)
    elif priority:
        result = box.recommend_products(requirement, filters, *priority)
    elif re.search(r"\b(recommend|suggest|best|good|need|want|looking for)\b", text) or follow_up:
        result = box.recommend_products(requirement, filters)
    elif box.retriever.index is not None and len(message.split()) > 3 and filters.max_price is None:
        result = box.semantic_search(requirement, filters)
    else:
        result = box.search_products(filters)
    session.requirement = requirement
    if not result["products"]:
        return (f"No product matches all of these requirements: {_active(box.session.filters)}. "
                "Try raising the budget, or say \"start over\".")
    return _listing(result["products"], "Here are the best matches:", priority[0] if priority else None)
