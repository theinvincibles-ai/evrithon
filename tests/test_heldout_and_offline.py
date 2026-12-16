"""Added 16 Dec: the fair held-out test set, and the offline phrases found in the audit's practice chats."""
import json

from core.accuracy import DATASETS, run_accuracy
from services.local_fallback import offline_context_analysis, offline_rewrite


def test_heldout_set_is_50_new_chats_in_five_groups():
    data = json.loads(DATASETS["heldout"].read_text(encoding="utf-8"))
    assert len(data) == 50
    assert {d["group"] for d in data} == {"harmless", "harassment", "exclusion", "rumour", "ambiguous"}
    assert len({d["id"] for d in data}) == 50
    tuning = {d.get("text") for d in json.loads(DATASETS["tuning"].read_text(encoding="utf-8"))}
    assert not tuning & {d["text"] for d in data}


def test_offline_rules_do_not_get_worse_on_heldout():
    rows = run_accuracy(None, dataset="heldout")
    assert sum(1 for r in rows if r[4]) >= 46          # 46/50 on 16 Dec; harmless chats must never be flagged
    assert all(r[4] for r in rows if r[1] in ("harmless", "ambiguous"))


def test_offline_catches_audit_practice_phrases():
    for chat in ["A: he's so annoying lol", "A: ur literally a clown", "A: tu toh ekdum faltu hai",
                 "A: lets make a new gc without priya", "A: everyone is saying riya cheated",
                 "A: don't sit with him at lunch", "A: koi isse baat mat karna"]:
        assert offline_context_analysis(chat).overall_level in ("concerning", "serious"), chat
    for chat in ["A: i'm dead 😂 that meme", "A: you're killing it in class bro", "A: send me the notes pls"]:
        assert offline_context_analysis(chat).overall_level in ("okay", "unclear"), chat


def test_offline_rewrite_softens_labels_into_feelings():
    assert "annoying" not in offline_rewrite("he's so annoying").rewrite
    assert "likes you" not in offline_rewrite("nobody likes you").rewrite
    assert offline_rewrite("great job").rewrite == "great job"
