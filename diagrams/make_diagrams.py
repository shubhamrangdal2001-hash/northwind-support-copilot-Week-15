#!/usr/bin/env python3
"""Render the architecture and request-sequence diagrams to PNG (matplotlib).

Mermaid sources (.mmd) are committed alongside for editing in Cloudairy or any
mermaid renderer; these PNGs are generated offline so the repo has images even
without network access.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))

NAVY = "#16213e"
TEAL = "#1f9e8f"
LIGHT = "#eaf3f2"
GREY = "#5b6472"
AMBER = "#e0a458"


def box(ax, x, y, w, h, label, fc=LIGHT, ec=NAVY, tc=NAVY, fs=10):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                linewidth=1.6, edgecolor=ec, facecolor=fc))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center",
            fontsize=fs, color=tc, weight="bold", wrap=True)


def arrow(ax, x1, y1, x2, y2, color=GREY, label=None, lx=None, ly=None):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=14, linewidth=1.5, color=color))
    if label:
        ax.text(lx if lx is not None else (x1 + x2) / 2,
                ly if ly is not None else (y1 + y2) / 2,
                label, ha="center", va="center", fontsize=8, color=color,
                style="italic", backgroundcolor="white")


def architecture():
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.set_xlim(0, 12); ax.set_ylim(0, 7); ax.axis("off")
    ax.text(6, 6.7, "Northwind Support Copilot - Architecture (v1)",
            ha="center", fontsize=14, weight="bold", color=NAVY)

    # Offline ingestion lane
    ax.text(2.4, 6.05, "Offline ingestion (batch)", ha="center", fontsize=9, color=GREY, style="italic")
    box(ax, 0.4, 5.0, 1.9, 0.8, "Source docs\n(help/changelog/policy)")
    box(ax, 2.6, 5.0, 1.7, 0.8, "Chunker\n(recursive)")
    box(ax, 4.6, 5.0, 1.7, 0.8, "Embedder\ntext-embedding-3-small")
    box(ax, 6.6, 5.0, 1.7, 0.8, "Chroma\nvector store", fc="#dfeeec", ec=TEAL, tc=NAVY)
    arrow(ax, 2.3, 5.4, 2.6, 5.4)
    arrow(ax, 4.3, 5.4, 4.6, 5.4)
    arrow(ax, 6.3, 5.4, 6.6, 5.4)

    # Online serving lane
    ax.text(2.0, 3.75, "Online serving (per query)", ha="center", fontsize=9, color=GREY, style="italic")
    box(ax, 0.4, 2.7, 1.6, 0.9, "Support agent\n(question)", fc="#f4ece0", ec=AMBER, tc=NAVY)
    box(ax, 2.3, 2.7, 1.6, 0.9, "API /\nOrchestrator")
    box(ax, 4.2, 2.7, 1.7, 0.9, "Retriever\n(top-k + filter)", fc="#dfeeec", ec=TEAL)
    box(ax, 6.2, 2.7, 1.8, 0.9, "Prompt assembly\n(context + cites)")
    box(ax, 8.3, 2.7, 1.7, 0.9, "LLM\n(answer + cites)", fc="#dfeeec", ec=TEAL)
    box(ax, 10.1, 2.7, 1.6, 0.9, "Grounding\n+ guardrails")

    arrow(ax, 2.0, 3.15, 2.3, 3.15)
    arrow(ax, 3.9, 3.15, 4.2, 3.15)
    arrow(ax, 5.9, 3.15, 6.2, 3.15)
    arrow(ax, 8.0, 3.15, 8.3, 3.15)
    arrow(ax, 10.0, 3.15, 10.1, 3.15)
    # retriever queries chroma
    arrow(ax, 5.05, 3.6, 7.0, 5.0, color=TEAL, label="k-NN query", lx=5.7, ly=4.5)

    # bounded action
    box(ax, 4.2, 1.1, 1.7, 0.8, "Bounded action\n(draft reply /\norder lookup)", fc="#f4ece0", ec=AMBER)
    box(ax, 6.2, 1.1, 1.8, 0.8, "Order API (mock)\nGET /v1/orders/{id}")
    arrow(ax, 7.1, 2.7, 5.5, 1.9, color=AMBER, label="tool call", lx=6.6, ly=2.4)
    arrow(ax, 5.9, 1.5, 6.2, 1.5, color=GREY)

    # answer back to agent
    arrow(ax, 10.9, 2.7, 1.2, 2.7, color=NAVY, label="grounded answer + citations", lx=6.0, ly=2.45)

    # eval / observability
    box(ax, 8.6, 5.0, 3.0, 0.8, "Offline eval + telemetry\n(hit-rate, groundedness, p95, cost)",
        fc="#f0eef6", ec="#6c5ce7", tc="#3b3a52", fs=9)

    fig.savefig(os.path.join(HERE, "architecture.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


def sequence():
    fig, ax = plt.subplots(figsize=(12, 7.5))
    ax.set_xlim(0, 12); ax.set_ylim(0, 8); ax.axis("off")
    ax.text(6, 7.6, "Request sequence: question -> retrieval -> generation -> action",
            ha="center", fontsize=13, weight="bold", color=NAVY)

    actors = ["Agent", "Orchestrator", "Retriever", "Chroma", "LLM", "Order API"]
    xs = [1.2, 3.2, 5.2, 7.0, 9.0, 11.0]
    for name, x in zip(actors, xs):
        box(ax, x - 0.8, 6.7, 1.6, 0.6, name, fc=LIGHT)
        ax.plot([x, x], [0.6, 6.7], color="#c2c8d0", linewidth=1, linestyle="--")

    steps = [
        (0, 1, "1. ask question"),
        (1, 2, "2. embed + retrieve(query, k)"),
        (2, 3, "3. k-NN search"),
        (3, 2, "4. top-k chunks + sources"),
        (2, 1, "5. ranked context"),
        (1, 4, "6. prompt(context, question)"),
        (4, 1, "7. draft answer + citations"),
        (1, 5, "8. bounded action: order lookup"),
        (5, 1, "9. order status"),
        (1, 0, "10. grounded answer + cites + action"),
    ]
    y = 6.2
    dy = 0.56
    for a, b, label in steps:
        x1, x2 = xs[a], xs[b]
        color = TEAL if "retriev" in label or "search" in label or "chunks" in label else NAVY
        if "action" in label or "order" in label.lower():
            color = AMBER
        arrow(ax, x1, y, x2, y, color=color)
        ax.text((x1 + x2) / 2, y + 0.12, label, ha="center", va="bottom",
                fontsize=8, color=color)
        y -= dy

    ax.text(6, 0.35, "If retrieval confidence < threshold or no citation: refuse / escalate to human (see failure-modes).",
            ha="center", fontsize=8.5, color="#b23b3b", style="italic")
    fig.savefig(os.path.join(HERE, "sequence.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    sequence()
    print("wrote architecture.png and sequence.png")
