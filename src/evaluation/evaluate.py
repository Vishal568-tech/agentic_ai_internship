"""Run all metrics. Usage: python -m src.evaluation.evaluate [--judge]

--judge also asks the LLM to score faithfulness and relevance from 1 to 5.
"""
import argparse
import json
import re
from statistics import mean

from src.agent.service import ShopService
from src.evaluation.cases import CHAT, RETRIEVAL
from src.evaluation.metrics import faithfulness, precision_at_k, recall_at_k, reciprocal_rank

K = 5
JUDGE = """Score the ANSWER from 1 to 5 on two criteria, using only the DATA.
faithfulness: every claim is supported by DATA. relevance: it answers the QUESTION.
Reply with JSON only: {{"faithfulness": n, "relevance": n}}
QUESTION: {q}
DATA: {data}
ANSWER: {a}"""


def evaluate_retrieval(service: ShopService) -> dict:
    index = service.retriever.index
    if index is None:
        return {}
    scores = []
    for query, truth in RETRIEVAL:
        relevant = set(service.repo.search_ids(truth))
        hits = index.search(query, k=200)
        retrieved = list(dict.fromkeys(h["product_id"] for h in hits))
        scores.append((precision_at_k(retrieved, relevant, K), recall_at_k(retrieved, relevant, K),
                       reciprocal_rank(retrieved, relevant), min(K, len(relevant)) / max(len(relevant), 1)))
    p, r, rr, best = (mean(column) for column in zip(*scores))
    return {f"precision@{K}": p, f"recall@{K}": r, f"recall@{K}_ceiling": best, "mrr": rr}


def evaluate_chat(service: ShopService, judge: bool = False) -> dict:
    faithful, relevant, quality, judged, modes = [], [], [], [], set()
    for message, truth, expected_tool in CHAT:
        reply = service.chat(message)
        modes.add(reply.mode)
        relevant.append(expected_tool in reply.tools_used)
        score = faithfulness(reply.answer, reply.products)
        if score is not None:
            faithful.append(score)
        if truth is not None:
            allowed = set(service.repo.search_ids(truth))
            shown = reply.products
            if shown:
                meets = mean(p.id in allowed for p in shown)
                stocked = mean(p.available_qty > 0 for p in shown)
                rated = mean((p.rating or 0) >= 3.5 for p in shown)
                quality.append((meets, stocked, rated))
            else:
                quality.append((0, 0, 0) if allowed else (1, 1, 1))
        if judge and service.llm:
            data = json.dumps([p.facts() for p in reply.products])
            text = service.llm.invoke(JUDGE.format(q=message, a=reply.answer, data=data)).text
            if match := re.search(r"\{.*\}", text, re.S):
                judged.append(json.loads(match[0]))
    meets, stocked, rated = (mean(column) for column in zip(*quality))
    result = {"mode": "+".join(sorted(modes)), "answer_faithfulness": mean(faithful) if faithful else None,
              "response_relevance_tool_match": mean(relevant), "rec_constraints_met": meets,
              "rec_in_stock": stocked, "rec_well_rated": rated}
    if judged:
        result |= {f"llm_judge_{k}": mean(j[k] for j in judged) for k in ("faithfulness", "relevance")}
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge", action="store_true")
    args = parser.parse_args()
    service = ShopService.from_settings()
    embedder = service.retriever.index.embedder.name if service.retriever.index else "none"
    print(f"Embedder: {embedder}")
    for title, result in (("Retrieval", evaluate_retrieval(service)),
                          ("Chat", evaluate_chat(service, args.judge))):
        print(f"\n{title}")
        for name, value in result.items():
            print(f"  {name:32} {value:.3f}" if isinstance(value, float) else f"  {name:32} {value}")


if __name__ == "__main__":
    main()
