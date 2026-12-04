"""
visualizations/network_view.py - Draws the Ripple Simulator network with Plotly.

Colours tell the story at a chosen step:
  grey = hasn't seen it, yellow = saw it and stopped it, red = forwarded it,
  dark red ring = saw a CHANGED version, special people have their own colours.
Red lines show the path the message travelled.
"""

import networkx as nx
import plotly.graph_objects as go

ROLE_COLOURS = {
    "Sender": "#7b2cbf", "You": "#1f6feb", "Target": "#f08c00",
    "Trusted friend": "#2f9e44", "Moderator": "#495057", "Trusted adult": "#0b7285",
}


def draw_network(graph, result, up_to_step, seed=7):
    position = nx.spring_layout(graph, seed=seed)   # seeded -> same picture every time

    # Grey lines: who is connected to whom
    edge_x, edge_y = [], []
    for a, b in graph.edges:
        edge_x += [position[a][0], position[b][0], None]
        edge_y += [position[a][1], position[b][1], None]
    figure = go.Figure()
    figure.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines", line=dict(color="#ced4da", width=1),
                                hoverinfo="skip", showlegend=False))

    # Red lines: the paths the message actually travelled (up to this step)
    path_x, path_y = [], []
    for a, b, step, version in result.edges_used:
        if step <= up_to_step:
            path_x += [position[a][0], position[b][0], None]
            path_y += [position[a][1], position[b][1], None]
    figure.add_trace(go.Scatter(x=path_x, y=path_y, mode="lines", line=dict(color="#e03131", width=3),
                                hoverinfo="skip", name="Message path"))

    xs, ys, colours, sizes, labels, hovers, outlines = [], [], [], [], [], [], []
    forwarded = set(result.forwarded)
    for person in graph.nodes:
        role = graph.nodes[person]["role"]
        seen_step = result.seen_at.get(person)
        has_seen = seen_step is not None and seen_step <= up_to_step
        if role in ROLE_COLOURS:
            colour = ROLE_COLOURS[role]
        elif not has_seen:
            colour = "#dee2e6"
        elif person in forwarded:
            colour = "#ff6b6b"
        else:
            colour = "#ffd43b"
        changed = has_seen and result.version_seen.get(person, 0) > 0
        status = "has not seen it" if not has_seen else f"saw it on step {seen_step}"
        if has_seen and person in forwarded:
            status += ", forwarded it"
        if changed:
            status += f", saw changed version #{result.version_seen[person]}"
        if person in result.warned:
            status += ", saw a respectful challenge/question"
        xs.append(position[person][0])
        ys.append(position[person][1])
        colours.append(colour)
        outlines.append("#862e2e" if changed else "#ffffff")
        sizes.append(26 if role != "Classmate" else 16)
        labels.append(person if role != "Classmate" else "")
        hovers.append(f"<b>{person}</b><br>{status}")

    figure.add_trace(go.Scatter(
        x=xs, y=ys, mode="markers+text", text=labels, textposition="top center",
        hovertext=hovers, hoverinfo="text", showlegend=False,
        marker=dict(color=colours, size=sizes, line=dict(color=outlines, width=3)),
    ))
    figure.update_layout(height=520, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white",
                         xaxis=dict(visible=False), yaxis=dict(visible=False),
                         legend=dict(orientation="h", y=-0.02))
    return figure


def draw_comparison(rows):
    """Bar chart comparing how many people saw the message for each choice."""
    names = [r["Your choice"] for r in rows]
    figure = go.Figure()
    figure.add_bar(name="People who saw it", x=names, y=[r["people_who_saw_it"] for r in rows], marker_color="#4dabf7")
    figure.add_bar(name="Saw a changed version", x=names, y=[r["saw_changed_version"] for r in rows], marker_color="#e8590c")
    figure.add_bar(name="Unresolved risk (0-100)", x=names, y=[r["unresolved_risk"] for r in rows], marker_color="#868e96")
    figure.update_layout(barmode="group", height=380, margin=dict(l=10, r=10, t=30, b=10),
                         legend=dict(orientation="h", y=1.12))
    return figure
