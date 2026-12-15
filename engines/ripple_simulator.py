"""
engines/ripple_simulator.py - MODULE B: the Ripple Simulator (signature feature).

A pretend class group chat is built as a NETWORK (a graph):
  - each person is a "node"
  - "these two people message each other" is an "edge"
A hurtful or unverified message starts with the Sender and reaches YOU.
You choose what to do. Then the program follows fixed rules, step by step,
to show how far the message could spread.

IMPORTANT: there is NO AI in this file. Every number comes from the rules below,
so the same settings + the same seed number ALWAYS give the same result.
This is a hypothetical, educational simulation - not a prediction about real people.

THE RULES (in plain words)
 1. Step 1: the Sender sends the message to You and to a few other classmates.
 2. Each classmate who receives it has a fixed "temptation number" between 0 and 1
    (picked once from the seed). If temptation < share chance, they forward it to
    all their friends who haven't seen it yet, on the next step. Otherwise they stop it.
 3. Each person who forwards has a fixed "editing number". If it is below the "mutation chance",
    they change the story a little (exaggerate it) before forwarding, and everyone they send it to
    sees that changed version. We count how many people saw a changed version.
 4. Your choices change the rules:
      Forward        -> you send it to all your friends.
      Don't forward  -> you stop it at you.
      Verify first   -> you don't forward, and you ask the Sender "what's the source?".
                        People who got it from the Sender see your question, so they are
                        less likely to share (share chance x 0.6).
      Challenge      -> you post a respectful reply. Your friends and the Sender's contacts
                        are much less likely to share (share chance x 0.4).
      Support        -> you message the targeted person privately: they are supported.
      Report         -> the group moderator removes the message after a delay. After that
                        no one can forward it.
      Trusted adult  -> the adult is told on step 2, talks to the class on step 3:
                        from then on everyone's share chance x 0.3, and the target is supported.
 5. The simulation stops when no one new sees the message, or at the step limit.
"""

import random
from dataclasses import dataclass, field

import networkx as nx

PRIMARY_ACTIONS = {
    "forward": "Forward the message",
    "dont_forward": "Don't forward it",
    "verify": "Verify before sharing (ask for a source)",
}
EXTRA_ACTIONS = {
    "challenge": "Challenge it respectfully in the group",
    "support": "Support the targeted person privately",
    "report": "Report it to the group moderator",
    "adult": "Tell a trusted adult",
}

# Rule numbers (kept here so they are easy to find, explain and change)
VERIFY_FACTOR = 0.6
CHALLENGE_FACTOR = 0.4
ADULT_FACTOR = 0.3
ADULT_TALK_STEP = 3

SPECIAL_ROLES = ["Sender", "You", "Target", "Trusted friend", "Moderator", "Trusted adult"]


@dataclass
class RippleSettings:
    class_size: int = 20          # number of classmates (not counting the special roles)
    friends_each: int = 4         # how many friends each classmate has in the chat
    share_chance: float = 0.5     # how tempting the message is to forward (0 to 1)
    mutation_chance: float = 0.2  # chance the story changes each time it's forwarded
    sender_contacts: int = 2      # how many classmates the Sender sends it to (besides you)
    report_delay: int = 2         # steps the moderator takes to remove a reported message
    max_steps: int = 8
    seed: int = 7                 # same seed -> same network and same result

    def checked(self):
        """Keep every setting inside a sensible range (so bad input can't break anything)."""
        s = RippleSettings(**self.__dict__)
        s.class_size = max(6, min(60, int(s.class_size)))
        s.friends_each = max(2, min(10, int(s.friends_each)))
        if s.friends_each % 2:          # the network maker needs an even number
            s.friends_each += 1
        s.friends_each = min(s.friends_each, s.class_size - 2)
        s.share_chance = max(0.0, min(1.0, float(s.share_chance)))
        s.mutation_chance = max(0.0, min(1.0, float(s.mutation_chance)))
        s.sender_contacts = max(0, min(s.class_size, int(s.sender_contacts)))
        s.report_delay = max(1, min(10, int(s.report_delay)))
        s.max_steps = max(2, min(20, int(s.max_steps)))
        s.seed = int(s.seed)
        return s


@dataclass
class RippleResult:
    action: str
    extras: list
    seen_at: dict              # person -> step they first saw it
    version_seen: dict         # person -> which version (0 = original, 1+ = changed)
    forwarded: list            # people who forwarded
    stopped: list              # people who saw it but did not forward
    warned: list               # people who saw a respectful challenge / source question
    edges_used: list           # (from, to, step, version)
    events: list               # timeline in plain words: (step, text)
    metrics: dict = field(default_factory=dict)


def build_network(settings):
    """Build the pretend class network. Same settings -> exactly the same network."""
    s = settings.checked()
    rng = random.Random(s.seed)
    classmates = nx.connected_watts_strogatz_graph(s.class_size, s.friends_each, 0.2, seed=s.seed)
    graph = nx.relabel_nodes(classmates, {i: f"Classmate {i + 1}" for i in range(s.class_size)})
    for name in graph.nodes:
        graph.nodes[name]["role"] = "Classmate"

    names = sorted(graph.nodes, key=lambda n: int(n.split()[-1]))
    for role in SPECIAL_ROLES:
        graph.add_node(role, role=role)

    graph.add_edge("Sender", "You")
    for friend in rng.sample(names, s.sender_contacts):
        graph.add_edge("Sender", friend)
    for friend in rng.sample(names, min(s.friends_each, len(names))):
        graph.add_edge("You", friend)
    for friend in rng.sample(names, 2):
        graph.add_edge("Target", friend)
    graph.add_edge("Target", "Trusted friend")
    graph.add_edge("You", "Trusted friend")
    graph.add_edge("Moderator", "You")
    graph.add_edge("Moderator", "Sender")
    graph.add_edge("Trusted adult", "You")
    graph.add_edge("Trusted adult", "Target")
    return graph


def fixed_rolls(graph, seed):
    """
    Give every person ONE temptation number and ONE editing number.
    They are picked once, so different choices are compared fairly on the same 'people'.
    """
    rng = random.Random(seed * 1000 + 1)
    temptation = {person: rng.random() for person in sorted(graph.nodes)}
    editing = {person: rng.random() for person in sorted(graph.nodes)}
    return temptation, editing


def simulate(settings, action="dont_forward", extras=()):
    """Run the simulation. No randomness happens here beyond the fixed, seeded rolls."""
    s = settings.checked()
    if action not in PRIMARY_ACTIONS:
        raise ValueError(f"Unknown action: {action}")
    extras = [e for e in EXTRA_ACTIONS if e in extras]   # keep a fixed order, drop unknowns
    graph = build_network(s)
    temptation, editing_roll = fixed_rolls(graph, s.seed)

    seen_at, version_seen = {"Sender": 0}, {"Sender": 0}
    forwarded, stopped, warned_people = [], [], set()
    edges_used, events = [], []
    removed_step = None
    target_supported_step = None
    arrivals = {}      # step -> people who saw it for the first time on that step

    # Step 1: the Sender sends to You and to their other contacts.
    to_send = []  # list of (from, to, version) to deliver this step
    for person in sorted(graph.neighbors("Sender")):
        if graph.nodes[person]["role"] in ("Classmate", "You"):
            to_send.append(("Sender", person, 0))
    events.append((1, f"The Sender posts the message. It reaches You and {len(to_send) - 1} other classmate(s)."))

    # Your choices take effect on step 2.
    if action == "verify":
        sender_contacts = [p for p in graph.neighbors("Sender") if graph.nodes[p]["role"] == "Classmate"]
        warned_people.update(sender_contacts)
        events.append((2, "You ask the Sender for a source. The people who got it from the Sender see your question."))
    if "challenge" in extras:
        heard = [p for p in graph.neighbors("You") if graph.nodes[p]["role"] == "Classmate"]
        heard += [p for p in graph.neighbors("Sender") if graph.nodes[p]["role"] == "Classmate"]
        warned_people.update(heard)
        events.append((2, f"You post a respectful challenge. {len(set(heard))} classmate(s) see it."))
    if "support" in extras:
        target_supported_step = 2
        events.append((2, "You message the targeted person privately to check they're okay."))
    if "report" in extras:
        removed_step = 1 + s.report_delay
        events.append((2, f"You report it. The moderator will remove it on step {removed_step}."))
    if "adult" in extras:
        events.append((2, "You tell a trusted adult."))
        events.append((ADULT_TALK_STEP, "The trusted adult talks to the class about sharing kindly and checks on the target."))
        if target_supported_step is None or target_supported_step > ADULT_TALK_STEP:
            target_supported_step = ADULT_TALK_STEP

    step = 1
    while to_send and step <= s.max_steps:
        if removed_step is not None and step >= removed_step:
            events.append((step, "The moderator has removed the message. It can't be forwarded any more."))
            break
        next_send = []
        new_people = []
        for sender, receiver, version in to_send:
            if receiver in seen_at:
                continue
            seen_at[receiver] = step
            version_seen[receiver] = version
            edges_used.append((sender, receiver, step, version))
            new_people.append(receiver)

        for person in sorted(new_people):
            role = graph.nodes[person]["role"]
            if role == "You":
                does_forward = action == "forward"
            elif role == "Classmate":
                chance = s.share_chance
                if person in warned_people:
                    chance *= CHALLENGE_FACTOR if "challenge" in extras else VERIFY_FACTOR
                if "adult" in extras and step + 1 >= ADULT_TALK_STEP:
                    chance *= ADULT_FACTOR
                does_forward = temptation[person] < chance
            else:
                does_forward = False   # Target, trusted friend, adult, moderator never forward it
            if does_forward:
                forwarded.append(person)
                edits_story = editing_roll[person] < s.mutation_chance
                new_version = version_seen[person] + (1 if edits_story else 0)
                for friend in sorted(graph.neighbors(person)):
                    if friend not in seen_at and graph.nodes[friend]["role"] in ("Classmate", "You", "Target", "Trusted friend"):
                        next_send.append((person, friend, new_version))
            else:
                stopped.append(person)
        if new_people:
            arrivals[step] = new_people
        to_send = next_send
        step += 1

    # Who saw a changed version? Anyone who has a friend that forwarded an edited copy, or a copy that was
    # already changed. This does not depend on who happened to be reached first, so the choices stay fair to compare.
    editors = {p for p in forwarded if editing_roll[p] < s.mutation_chance}
    changed = set()
    growing = True
    while growing:
        growing = False
        for person in seen_at:
            if person in changed or person == "Sender":
                continue
            if any(f in forwarded and (f in editors or f in changed) for f in graph.neighbors(person)):
                changed.add(person)
                growing = True
    for person in changed:
        version_seen[person] = max(version_seen.get(person, 0), 1)
    for arrival_step, people in arrivals.items():
        text = f"{len(people)} new person(s) see it"
        changed_count = sum(1 for p in people if version_seen[p] > 0)
        if changed_count:
            text += f" ({changed_count} saw a changed, exaggerated version)"
        if "Target" in people:
            text += ". The targeted person sees it"
        events.append((arrival_step, text + "."))

    result = RippleResult(action=action, extras=extras, seen_at=seen_at, version_seen=version_seen,
                          forwarded=forwarded, stopped=stopped, warned=sorted(warned_people),
                          edges_used=edges_used, events=sorted(events, key=lambda e: e[0]))
    result.metrics = calculate_metrics(graph, result, removed_step, target_supported_step, "adult" in extras)
    return result


def calculate_metrics(graph, result, removed_step, target_supported_step, adult_involved):
    """Turn the simulation into numbers. The 'unresolved risk' formula is written out below."""
    people = len(graph.nodes) - 1           # everyone except the Sender
    exposed = len(result.seen_at) - 1
    changed = sum(1 for p, v in result.version_seen.items() if v > 0)
    target_saw = "Target" in result.seen_at
    target_supported = target_supported_step is not None
    last_step = max(result.seen_at.values()) if result.seen_at else 0
    exposure_share = exposed / people if people else 0
    changed_share = changed / people if people else 0

    # UNRESOLVED RISK (0-100), a simple teaching score:
    #   50 points x share of people who saw it
    # + 20 points x share of the whole network that saw a changed version
    # + 15 points if the target saw it and nobody supported them
    # + 15 points if nobody reported it or told an adult
    risk = 50 * exposure_share + 20 * changed_share
    risk += 15 if (target_saw and not target_supported) else 0
    risk += 15 if (removed_step is None and not adult_involved) else 0

    # The same four parts, kept separately so the app can show "where your points came from".
    # (This only splits up the score above. It does not change it.)
    risk_parts = {
        "saw_it": round(50 * exposure_share),
        "changed_version": round(20 * changed_share),
        "target_alone": 15 if (target_saw and not target_supported) else 0,
        "nobody_reported": 15 if (removed_step is None and not adult_involved) else 0,
    }

    return {
        "people_in_network": people,
        "people_who_saw_it": exposed,
        "percent_who_saw_it": round(100 * exposure_share),
        "people_who_forwarded": len(result.forwarded),
        "saw_changed_version": changed,
        "most_changed_version": max(result.version_seen.values()) if result.version_seen else 0,
        "spread_steps": last_step,
        "target_saw_it": target_saw,
        "target_supported": target_supported,
        "removed_on_step": removed_step,
        "trusted_adult_involved": adult_involved,
        "unresolved_risk": round(risk),
        "risk_parts": risk_parts,
    }


def compare_paths(settings, extras=()):
    """Run every main choice with the same settings and extras, so they can be compared."""
    rows = []
    for action, label in PRIMARY_ACTIONS.items():
        m = simulate(settings, action, extras).metrics
        rows.append({"Your choice": label, **m})
    baseline = simulate(settings, "forward", ()).metrics
    rows.append({"Your choice": "Forward, and do nothing else (worst case)", **baseline})
    return rows


def choice_label(action, extras=()):
    """'Verify before sharing (ask for a source) + Report it to the group moderator' style label."""
    return " + ".join([PRIMARY_ACTIONS[action]] + [EXTRA_ACTIONS[e] for e in EXTRA_ACTIONS if e in extras])


def best_next_choice(settings, action, extras=()):
    """
    "Try next": run EVERY main choice with EVERY mix of extra actions on the same pretend class (3 x 16 = 48 runs)
    and return the one with the lowest risk. Ties go to the choice with fewer extra actions (easier to do).
    Returns None if nothing beats the student's own choice. The AI never picks this: the fixed rules do.
    """
    from itertools import combinations

    current = simulate(settings, action, extras).metrics["unresolved_risk"]
    best = None
    names = list(EXTRA_ACTIONS)
    for size in range(len(names) + 1):
        for combo in combinations(names, size):
            for main in PRIMARY_ACTIONS:
                if main == action and set(combo) == set(extras):
                    continue
                m = simulate(settings, main, combo).metrics
                if best is None or m["unresolved_risk"] < best["metrics"]["unresolved_risk"]:
                    best = {"action": main, "extras": list(combo), "metrics": m, "label": choice_label(main, combo)}
    if best is None or best["metrics"]["unresolved_risk"] >= current:
        return None
    return best
