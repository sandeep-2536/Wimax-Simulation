"""Self-contained HTML5/CSS3/SVG/JS animated WiMAX MAC network components for Streamlit."""
from __future__ import annotations

import html
import json
from typing import Any, Dict

import streamlit as st
import streamlit.components.v1 as components


_SHARED_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg-root: #070d1a;
    --bg-card: #0c162b;
    --bg-elevated: #111e38;
    --bg-subtle: rgba(15, 23, 42, 0.72);
    --border: rgba(148, 163, 184, 0.16);
    --border-bright: rgba(56, 189, 248, 0.45);
    --text-main: #f1f5f9;
    --text-muted: #94a3b8;
    --text-dim: #64748b;
    --voice: #f43f5e;
    --video: #3b82f6;
    --data: #10b981;
    --tx-green: #10b981;
    --drop-red: #ef4444;
    --backlog-amber: #f59e0b;
    --accent: #38bdf8;
  }
  html, body {
    background: transparent;
    color: var(--text-main);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    line-height: 1.45;
    -webkit-font-smoothing: antialiased;
  }
  .shell {
    background: linear-gradient(180deg, #0b1326 0%, #070d1a 100%);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 16px;
    box-shadow: 0 18px 40px rgba(2, 6, 23, 0.55);
  }
  .toolbar {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }
  .title-group {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .title-main {
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.01em;
    color: #f8fafc;
  }
  .pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    border: 1px solid var(--border);
    background: rgba(15, 23, 42, 0.85);
    color: var(--text-muted);
    white-space: nowrap;
  }
  .pill-model {
    border-color: rgba(56, 189, 248, 0.35);
    color: #7dd3fc;
    background: rgba(14, 116, 144, 0.18);
  }
  .pill-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
  }
  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
  }
  .btn {
    background: var(--bg-elevated);
    color: var(--text-main);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 11px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.16s ease;
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .btn:hover:not(:disabled) {
    border-color: var(--accent);
    background: #172747;
    transform: translateY(-1px);
  }
  .btn:disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }
  .btn-primary {
    background: linear-gradient(135deg, #0284c7, #2563eb);
    border-color: rgba(125, 211, 252, 0.45);
    color: #ffffff;
  }
  .btn-primary:hover:not(:disabled) {
    background: linear-gradient(135deg, #0ea5e9, #3b82f6);
  }
  .speed-group {
    display: inline-flex;
    background: #091122;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 2px;
    margin-left: 4px;
  }
  .speed-btn {
    background: transparent;
    color: var(--text-muted);
    border: none;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.15s ease;
  }
  .speed-btn.active {
    background: #1d4ed8;
    color: #ffffff;
  }
  .stepper {
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 6px;
    margin: 12px 0;
  }
  .step-pill {
    background: #0b1427;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 7px 8px;
    text-align: left;
    cursor: pointer;
    transition: all 0.18s ease;
    color: var(--text-muted);
  }
  .step-pill:hover {
    border-color: rgba(56, 189, 248, 0.4);
  }
  .step-pill.done {
    border-color: rgba(16, 185, 129, 0.3);
    background: rgba(16, 185, 129, 0.07);
    color: #cbd5e1;
  }
  .step-pill.active {
    border-color: var(--accent);
    background: rgba(56, 189, 248, 0.14);
    color: #ffffff;
    box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.25);
  }
  .step-num {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-dim);
    font-weight: 700;
  }
  .step-pill.active .step-num { color: #7dd3fc; }
  .step-name {
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .canvas-wrap {
    background: radial-gradient(circle at 50% 0%, rgba(30, 64, 175, 0.16), transparent 65%), #070e1d;
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 10px;
    overflow: hidden;
  }
  svg.network-svg {
    width: 100%;
    height: auto;
    display: block;
  }
  .flow-strip {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: center;
    gap: 6px;
    margin-top: 10px;
    padding: 8px 10px;
    background: rgba(11, 20, 39, 0.85);
    border: 1px solid var(--border);
    border-radius: 10px;
  }
  .flow-node {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.04em;
    padding: 4px 8px;
    border-radius: 6px;
    color: var(--text-dim);
    background: rgba(15, 23, 42, 0.8);
    border: 1px solid transparent;
    transition: all 0.2s ease;
  }
  .flow-node.active {
    color: #e0f2fe;
    background: rgba(2, 132, 199, 0.25);
    border-color: rgba(56, 189, 248, 0.55);
  }
  .flow-arrow {
    color: #475569;
    font-size: 11px;
    font-weight: 700;
  }
  .bottom-grid {
    display: grid;
    grid-template-columns: 1.15fr 1fr 0.95fr;
    gap: 12px;
    margin-top: 12px;
  }
  .card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 13px 14px;
    display: flex;
    flex-direction: column;
  }
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 10px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border);
  }
  .card-title {
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #93c5fd;
  }
  .stage-badge {
    font-size: 10px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.16);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.35);
  }
  .explain-question {
    font-size: 11px;
    font-weight: 700;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 4px;
  }
  .explain-headline {
    font-size: 14px;
    font-weight: 600;
    color: #f8fafc;
    margin-bottom: 8px;
  }
  .explain-detail {
    font-size: 12.5px;
    color: #cbd5e1;
    background: rgba(15, 23, 42, 0.65);
    border-left: 3px solid var(--accent);
    padding: 8px 10px;
    border-radius: 0 8px 8px 0;
  }
  .outcome-banner {
    margin-top: 10px;
    padding: 8px 10px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .outcome-tx {
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.38);
    color: #6ee7b7;
  }
  .outcome-drop {
    background: rgba(239, 68, 68, 0.12);
    border: 1px solid rgba(239, 68, 68, 0.38);
    color: #fca5a5;
  }
  .outcome-backlog {
    background: rgba(245, 158, 11, 0.12);
    border: 1px solid rgba(245, 158, 11, 0.38);
    color: #fcd34d;
  }
  table.info-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }
  table.info-table tr {
    border-bottom: 1px solid rgba(148, 163, 184, 0.09);
    transition: background 0.15s ease;
  }
  table.info-table tr:last-child { border-bottom: none; }
  table.info-table tr.row-highlight {
    background: rgba(56, 189, 248, 0.11);
  }
  table.info-table td {
    padding: 4.5px 6px;
    vertical-align: middle;
  }
  table.info-table td.param {
    color: var(--text-muted);
    font-weight: 500;
    width: 44%;
  }
  table.info-table td.val {
    color: #f8fafc;
    font-weight: 600;
    text-align: right;
    font-variant-numeric: tabular-nums;
  }
  .timeline-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .tl-item {
    display: grid;
    grid-template-columns: 22px 1fr;
    gap: 8px;
    padding: 6px 8px;
    border-radius: 8px;
    border: 1px solid transparent;
    background: rgba(15, 23, 42, 0.45);
    transition: all 0.2s ease;
  }
  .tl-item.active {
    background: rgba(56, 189, 248, 0.12);
    border-color: rgba(56, 189, 248, 0.35);
  }
  .tl-item.future {
    opacity: 0.48;
  }
  .tl-num {
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background: #1e293b;
    color: #cbd5e1;
    font-size: 11px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-top: 1px;
  }
  .tl-item.active .tl-num {
    background: #0284c7;
    color: #ffffff;
  }
  .tl-top {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 6px;
  }
  .tl-time {
    font-size: 11px;
    font-weight: 700;
    color: #7dd3fc;
    font-variant-numeric: tabular-nums;
  }
  .tl-kind {
    font-size: 9.5px;
    font-weight: 700;
    text-transform: uppercase;
    padding: 1px 6px;
    border-radius: 999px;
    letter-spacing: 0.04em;
  }
  .tl-kind-measured {
    background: rgba(16, 185, 129, 0.14);
    color: #6ee7b7;
  }
  .tl-kind-conceptual {
    background: rgba(148, 163, 184, 0.16);
    color: #cbd5e1;
  }
  .tl-title {
    font-size: 12px;
    font-weight: 600;
    color: #f1f5f9;
    margin-top: 2px;
  }
  .tl-note {
    font-size: 11px;
    color: var(--text-muted);
  }
  .lane-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-top: 12px;
  }
  .lane-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 11px 12px;
  }
  .lane-card-title {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    font-size: 13px;
    font-weight: 700;
  }
  .lane-row {
    display: flex;
    justify-content: space-between;
    font-size: 11.5px;
    padding: 3px 0;
    border-bottom: 1px solid rgba(148, 163, 184, 0.08);
  }
  .lane-row span:first-child { color: var(--text-muted); }
  .lane-row span:last-child { color: #f8fafc; font-weight: 600; text-align: right; }
  .lane-decision {
    margin-top: 8px;
    font-size: 11px;
    color: #cbd5e1;
    background: rgba(15, 23, 42, 0.72);
    padding: 6px 8px;
    border-radius: 8px;
    border: 1px solid rgba(148, 163, 184, 0.12);
    word-break: break-word;
  }
  .insight-bar {
    margin-top: 10px;
    padding: 10px 12px;
    border-radius: 10px;
    background: rgba(14, 116, 144, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.3);
    font-size: 12.5px;
    color: #e0f2fe;
  }
  @keyframes dashFlow {
    to { stroke-dashoffset: -24; }
  }
  .animated-link {
    stroke-dasharray: 6 6;
    animation: dashFlow 1.1s linear infinite;
  }
  @media (max-width: 980px) {
    .bottom-grid { grid-template-columns: 1fr; }
    .lane-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .stepper { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  }
  @media (max-width: 600px) {
    .lane-grid { grid-template-columns: 1fr; }
    .stepper { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
"""


def _safe_json(data: Dict[str, Any]) -> str:
    return json.dumps(data).replace("</", "<\\/")


def render_single_packet_animation(payload: Dict[str, Any], height: int = 910, autoplay: bool = True) -> None:
    """Render the interactive 6-stage single-scheduler WiMAX packet animation."""
    data_json = _safe_json(payload)
    autoplay_js = "true" if autoplay else "false"
    scen = html.escape(str(payload["scenario"]))
    sched = html.escape(str(payload["scheduler"]))
    pkt_id = int(payload["packet_id"])
    ss_label = html.escape(str(payload["subscriber_label"]))
    traffic_label = html.escape(str(payload["traffic_label"]))
    traffic_color = html.escape(str(payload["traffic_color"]))
    sched_color = html.escape(str(payload["scheduler_color"]))
    size_bytes = int(payload["size_bytes"])

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>{_SHARED_CSS}</style>
</head>
<body>
<div class="shell">
  <div class="toolbar">
    <div class="title-group">
      <span class="title-main">WiMAX Network Packet Flow</span>
      <span class="pill pill-model">WiMAX-Inspired MAC-Level Model (No PHY/OFDMA)</span>
      <span class="pill" style="border-color:{sched_color}55;color:#f8fafc;">
        <span class="pill-dot" style="background:{sched_color};"></span>{sched}
      </span>
      <span class="pill" style="border-color:{traffic_color}66;color:#f8fafc;">
        <span class="pill-dot" style="background:{traffic_color};"></span>
        PKT #{pkt_id:,} · {ss_label} · {traffic_label} · {size_bytes:,} B
      </span>
      <span class="pill">{scen}</span>
    </div>
    <div class="controls">
      <button class="btn" id="btn-prev" title="Previous Stage">⏮ Prev</button>
      <button class="btn btn-primary" id="btn-play" title="Play / Pause Animation">▶ Play</button>
      <button class="btn" id="btn-next" title="Next Stage">Next ⏭</button>
      <button class="btn" id="btn-reset" title="Reset to Stage 1">↺ Reset</button>
      <button class="btn" id="btn-loop" title="Loop animation continuously">🔁 Loop</button>
      <div class="speed-group" role="group" aria-label="Animation speed">
        <button class="speed-btn" data-speed="0.5">0.5x</button>
        <button class="speed-btn active" data-speed="1">1x</button>
        <button class="speed-btn" data-speed="2">2x</button>
      </div>
    </div>
  </div>

  <div class="stepper" id="stepper">
    <button class="step-pill active" data-stage="1"><div class="step-num">Stage 1</div><div class="step-name">Packet Generation</div></button>
    <button class="step-pill" data-stage="2"><div class="step-num">Stage 2</div><div class="step-name">Packet Arrival</div></button>
    <button class="step-pill" data-stage="3"><div class="step-num">Stage 3</div><div class="step-name">Queue Admission</div></button>
    <button class="step-pill" data-stage="4"><div class="step-num">Stage 4</div><div class="step-name">MAC Scheduling</div></button>
    <button class="step-pill" data-stage="5"><div class="step-num">Stage 5</div><div class="step-name">Frame TX</div></button>
    <button class="step-pill" data-stage="6"><div class="step-num">Stage 6</div><div class="step-name">Final Result</div></button>
  </div>

  <div class="canvas-wrap">
    <svg class="network-svg" viewBox="0 0 1160 390" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation="4" result="blur" />
          <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <marker id="arrowHead" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,1 L7,4 L0,7 Z" fill="#475569" />
        </marker>
        <marker id="arrowActive" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,1 L7,4 L0,7 Z" fill="#38bdf8" />
        </marker>
        <marker id="arrowDrop" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
          <path d="M0,1 L7,4 L0,7 Z" fill="#ef4444" />
        </marker>
      </defs>

      <!-- Background Grid Subtle -->
      <pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse">
        <path d="M 28 0 L 0 0 0 28" fill="none" stroke="rgba(148,163,184,0.045)" stroke-width="1"/>
      </pattern>
      <rect width="1160" height="390" fill="url(#grid)" rx="10" />

      <!-- LINK 1: SS/Generator -> Subscriber Queue -->
      <path id="link-arrival" d="M 222 172 L 308 172" stroke="#334155" stroke-width="3" fill="none" marker-end="url(#arrowHead)" />
      <text x="265" y="156" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="700">ARRIVAL</text>
      <text id="svg-arrival-time" x="265" y="191" text-anchor="middle" fill="#7dd3fc" font-size="10" font-weight="600"></text>

      <!-- LINK 2: Subscriber Queue -> MAC Scheduler -->
      <path id="link-sched" d="M 556 172 L 626 172" stroke="#334155" stroke-width="3" fill="none" marker-end="url(#arrowHead)" />
      <text x="591" y="156" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="700">HEAD</text>
      <text x="591" y="191" text-anchor="middle" fill="#64748b" font-size="9.5" font-weight="600">ELIGIBLE</text>

      <!-- LINK 3: MAC Scheduler -> Base Station Frame TX -->
      <path id="link-tx" d="M 822 172 L 892 172" stroke="#334155" stroke-width="3" fill="none" marker-end="url(#arrowHead)" />
      <text x="857" y="156" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="700">FRAME TX</text>
      <text id="svg-frame-label" x="857" y="191" text-anchor="middle" fill="#6ee7b7" font-size="10" font-weight="600"></text>

      <!-- LINK 4: Overflow Drop Path -->
      <path id="link-drop" d="M 432 278 L 432 308" stroke="#334155" stroke-width="2.5" stroke-dasharray="4 4" fill="none" marker-end="url(#arrowHead)" />

      <!-- NODE 1: SUBSCRIBER STATION & TRAFFIC GENERATOR -->
      <g id="node-ss">
        <rect id="box-ss" x="18" y="42" width="202" height="240" rx="14" fill="#0d182f" stroke="rgba(148,163,184,0.22)" stroke-width="1.5" />
        <text x="32" y="65" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">SUBSCRIBER STATION</text>
        <!-- SS Vector Icon -->
        <g transform="translate(32, 76)">
          <rect x="0" y="0" width="32" height="32" rx="8" fill="rgba(56,189,248,0.14)" stroke="rgba(56,189,248,0.35)" />
          <path d="M16 23 L16 11 M11 14 A7 7 0 0 1 21 14 M8 11 A11 11 0 0 1 24 11" stroke="#38bdf8" stroke-width="1.8" fill="none" stroke-linecap="round"/>
          <circle cx="16" cy="24" r="2" fill="#38bdf8"/>
        </g>
        <text id="svg-ss-id" x="74" y="91" fill="#f8fafc" font-size="15" font-weight="700">SS-00</text>
        <text x="74" y="106" fill="#64748b" font-size="10.5">Poisson Traffic Generator</text>

        <!-- Traffic Streams -->
        <g id="gen-voice" transform="translate(30, 124)">
          <rect width="178" height="38" rx="8" fill="#091122" stroke="rgba(244,63,94,0.28)" stroke-width="1.2"/>
          <circle cx="16" cy="19" r="5" fill="#f43f5e"/>
          <text x="28" y="17" fill="#f8fafc" font-size="11.5" font-weight="700">Voice</text>
          <text x="28" y="30" fill="#94a3b8" font-size="9.5">160 B · Prio 3</text>
          <text x="166" y="23" text-anchor="end" fill="#fda4af" font-size="10" font-weight="700">VOICE</text>
        </g>
        <g id="gen-video" transform="translate(30, 170)">
          <rect width="178" height="38" rx="8" fill="#091122" stroke="rgba(59,130,246,0.28)" stroke-width="1.2"/>
          <circle cx="16" cy="19" r="5" fill="#3b82f6"/>
          <text x="28" y="17" fill="#f8fafc" font-size="11.5" font-weight="700">Video</text>
          <text x="28" y="30" fill="#94a3b8" font-size="9.5">1,200 B · Prio 2</text>
          <text x="166" y="23" text-anchor="end" fill="#93c5fd" font-size="10" font-weight="700">VIDEO</text>
        </g>
        <g id="gen-data" transform="translate(30, 216)">
          <rect width="178" height="38" rx="8" fill="#091122" stroke="rgba(16,185,129,0.28)" stroke-width="1.2"/>
          <circle cx="16" cy="19" r="5" fill="#10b981"/>
          <text x="28" y="17" fill="#f8fafc" font-size="11.5" font-weight="700">Data</text>
          <text x="28" y="30" fill="#94a3b8" font-size="9.5">1,500 B · Prio 1</text>
          <text x="166" y="23" text-anchor="end" fill="#6ee7b7" font-size="10" font-weight="700">DATA</text>
        </g>
      </g>

      <!-- NODE 2: SUBSCRIBER QUEUE (VOICE / VIDEO / DATA) -->
      <g id="node-queue">
        <rect id="box-queue" x="312" y="42" width="242" height="236" rx="14" fill="#0d182f" stroke="rgba(148,163,184,0.22)" stroke-width="1.5" />
        <text x="326" y="65" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">SUBSCRIBER QUEUE</text>
        <text id="svg-queue-occ" x="540" y="65" text-anchor="end" fill="#7dd3fc" font-size="11" font-weight="700">0 / 210</text>

        <!-- Shared Buffer Capacity Meter -->
        <rect x="326" y="75" width="214" height="8" rx="4" fill="#091122" stroke="rgba(148,163,184,0.16)" />
        <rect id="svg-queue-bar" x="326" y="75" width="0" height="8" rx="4" fill="#38bdf8" />
        <text id="svg-queue-delta" x="326" y="96" fill="#94a3b8" font-size="10">Shared capacity across 3 classes</text>

        <!-- Voice Sub-queue -->
        <g id="q-row-voice" transform="translate(326, 108)">
          <rect width="214" height="44" rx="8" fill="#091122" stroke="rgba(244,63,94,0.28)" stroke-width="1.2" />
          <text x="10" y="18" fill="#fda4af" font-size="10.5" font-weight="700">Voice Queue</text>
          <text id="q-cnt-voice" x="204" y="18" text-anchor="end" fill="#f8fafc" font-size="11" font-weight="700">0 pkts</text>
          <g id="q-blocks-voice" transform="translate(10, 25)"></g>
        </g>

        <!-- Video Sub-queue -->
        <g id="q-row-video" transform="translate(326, 160)">
          <rect width="214" height="44" rx="8" fill="#091122" stroke="rgba(59,130,246,0.28)" stroke-width="1.2" />
          <text x="10" y="18" fill="#93c5fd" font-size="10.5" font-weight="700">Video Queue</text>
          <text id="q-cnt-video" x="204" y="18" text-anchor="end" fill="#f8fafc" font-size="11" font-weight="700">0 pkts</text>
          <g id="q-blocks-video" transform="translate(10, 25)"></g>
        </g>

        <!-- Data Sub-queue -->
        <g id="q-row-data" transform="translate(326, 212)">
          <rect width="214" height="44" rx="8" fill="#091122" stroke="rgba(16,185,129,0.28)" stroke-width="1.2" />
          <text x="10" y="18" fill="#6ee7b7" font-size="10.5" font-weight="700">Data Queue</text>
          <text id="q-cnt-data" x="204" y="18" text-anchor="end" fill="#f8fafc" font-size="11" font-weight="700">0 pkts</text>
          <g id="q-blocks-data" transform="translate(10, 25)"></g>
        </g>
      </g>

      <!-- OVERFLOW DROP DOCK -->
      <g id="node-drop" transform="translate(312, 314)">
        <rect id="box-drop" width="242" height="58" rx="10" fill="#0b1222" stroke="rgba(239,68,68,0.25)" stroke-width="1.3" />
        <circle cx="20" cy="24" r="8" fill="rgba(239,68,68,0.18)" stroke="#ef4444" stroke-width="1.4" />
        <path d="M17 21 L23 27 M23 21 L17 27" stroke="#ef4444" stroke-width="1.8" stroke-linecap="round" />
        <text x="34" y="22" fill="#fca5a5" font-size="10.5" font-weight="700">OVERFLOW DROP</text>
        <text id="svg-drop-sub" x="34" y="38" fill="#94a3b8" font-size="9.5">Buffer admission check</text>
        <rect x="164" y="11" width="70" height="36" rx="8" fill="rgba(15,23,42,0.7)" stroke="rgba(239,68,68,0.28)" stroke-dasharray="3 3" />
      </g>

      <!-- NODE 3: MAC SCHEDULER -->
      <g id="node-sched">
        <rect id="box-sched" x="630" y="42" width="190" height="240" rx="14" fill="#0d182f" stroke="rgba(148,163,184,0.22)" stroke-width="1.5" />
        <text x="644" y="65" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">MAC SCHEDULER</text>
        <!-- Algorithm Pill -->
        <rect id="svg-algo-bg" x="644" y="76" width="162" height="28" rx="8" fill="rgba(56,189,248,0.14)" stroke="rgba(56,189,248,0.4)" />
        <text id="svg-algo-name" x="725" y="94" text-anchor="middle" fill="#f8fafc" font-size="12" font-weight="700">FCFS</text>

        <!-- Scheduler Core Icon -->
        <circle id="svg-sched-ring" cx="725" cy="144" r="24" fill="#091122" stroke="#38bdf8" stroke-width="2" />
        <path d="M715 138 L735 138 M715 144 L735 144 M715 150 L728 150" stroke="#7dd3fc" stroke-width="2" stroke-linecap="round" />

        <!-- Waiting Queues Summary -->
        <rect x="644" y="182" width="162" height="84" rx="9" fill="#091122" stroke="rgba(148,163,184,0.16)" />
        <text x="654" y="198" fill="#94a3b8" font-size="9.5" font-weight="700" letter-spacing="0.05em">COMPETING QUEUES</text>
        <text id="svg-wait-voice" x="654" y="216" fill="#fda4af" font-size="10.5" font-weight="600">Voice: 0</text>
        <text id="svg-wait-video" x="654" y="232" fill="#93c5fd" font-size="10.5" font-weight="600">Video: 0</text>
        <text id="svg-wait-data" x="654" y="248" fill="#6ee7b7" font-size="10.5" font-weight="600">Data: 0</text>
        <text id="svg-wait-ss" x="796" y="248" text-anchor="end" fill="#94a3b8" font-size="10">0 SS</text>
      </g>

      <!-- NODE 4: BASE STATION & FRAME TRANSMISSION -->
      <g id="node-bs">
        <rect id="box-bs" x="896" y="42" width="252" height="248" rx="14" fill="#0d182f" stroke="rgba(148,163,184,0.22)" stroke-width="1.5" />
        <text x="910" y="65" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">BASE STATION (BS)</text>
        <!-- BS Tower Icon -->
        <g transform="translate(910, 76)">
          <rect x="0" y="0" width="32" height="32" rx="8" fill="rgba(16,185,129,0.14)" stroke="rgba(16,185,129,0.35)" />
          <path d="M16 8 L10 25 L22 25 Z M16 14 L16 25" stroke="#10b981" stroke-width="1.6" fill="none" stroke-linejoin="round" />
          <circle cx="16" cy="8" r="2" fill="#34d399" />
        </g>
        <text x="952" y="91" fill="#f8fafc" font-size="13.5" font-weight="700">MAC Frame Service</text>
        <text id="svg-link-rate" x="952" y="106" fill="#64748b" font-size="10">10.0 Mbps shared link</text>

        <!-- MAC Frame Capacity Bar -->
        <rect x="910" y="122" width="224" height="58" rx="9" fill="#091122" stroke="rgba(148,163,184,0.16)" />
        <text id="svg-frame-hdr" x="920" y="139" fill="#cbd5e1" font-size="10.5" font-weight="700">MAC Frame: —</text>
        <rect x="920" y="148" width="204" height="10" rx="5" fill="#1e293b" />
        <rect id="svg-frame-before" x="920" y="148" width="0" height="10" rx="5" fill="#475569" />
        <rect id="svg-frame-pkt" x="920" y="148" width="0" height="10" rx="5" fill="#10b981" />
        <text id="svg-frame-bits" x="920" y="172" fill="#94a3b8" font-size="9.5">0 / 50,000 bits</text>

        <!-- Final Transmission Output Result Box -->
        <rect id="box-result" x="910" y="192" width="224" height="84" rx="10" fill="#091122" stroke="rgba(148,163,184,0.22)" stroke-width="1.4" />
        <text x="922" y="211" fill="#94a3b8" font-size="9.5" font-weight="700" letter-spacing="0.06em">TRANSMISSION RESULT</text>
        <text id="svg-result-title" x="922" y="233" fill="#f8fafc" font-size="12.5" font-weight="700">Pending...</text>
        <text id="svg-result-sub" x="922" y="252" fill="#94a3b8" font-size="9.5">Awaiting stage</text>
        <!-- Dedicated Packet Landing Slot on Right (Zero Text Overlap) -->
        <rect x="1046" y="214" width="80" height="50" rx="9" fill="rgba(15,23,42,0.65)" stroke="rgba(16,185,129,0.28)" stroke-dasharray="3 3" />
      </g>

      <!-- BACKLOG INDICATOR DOCK (below MAC Scheduler) -->
      <g id="node-backlog" transform="translate(612, 314)">
        <rect id="box-backlog" width="234" height="58" rx="10" fill="#0b1222" stroke="rgba(245,158,11,0.25)" stroke-width="1.3" />
        <circle cx="20" cy="24" r="8" fill="rgba(245,158,11,0.18)" stroke="#f59e0b" stroke-width="1.4" />
        <path d="M20 19 L20 24 L24 26" stroke="#f59e0b" stroke-width="1.7" fill="none" stroke-linecap="round" />
        <text x="34" y="22" fill="#fcd34d" font-size="10.5" font-weight="700">END BACKLOG</text>
        <text id="svg-backlog-sub" x="34" y="38" fill="#94a3b8" font-size="9.5">Admitted, queued at end</text>
        <rect x="156" y="11" width="70" height="36" rx="8" fill="rgba(15,23,42,0.7)" stroke="rgba(245,158,11,0.28)" stroke-dasharray="3 3" />
      </g>

      <!-- ANIMATED PACKET TOKEN -->
      <g id="pkt-token" transform="translate(118, 172)" filter="url(#glow)">
        <rect id="pkt-pill" x="-38" y="-17" width="76" height="34" rx="10" fill="#0f172a" stroke="#f43f5e" stroke-width="2.4" />
        <circle id="pkt-dot" cx="-24" cy="0" r="5" fill="#f43f5e" />
        <text id="pkt-id-txt" x="-14" y="-2" fill="#ffffff" font-size="10.5" font-weight="700">#0</text>
        <text id="pkt-size-txt" x="-14" y="10" fill="#cbd5e1" font-size="9" font-weight="600">160 B</text>
        <rect id="pkt-tag-bg" x="-34" y="-33" width="68" height="14" rx="4" fill="#0b1326" stroke="rgba(148,163,184,0.3)" stroke-width="0.8" />
        <text id="pkt-tag-txt" x="0" y="-23" text-anchor="middle" fill="#e2e8f0" font-size="8.5" font-weight="700">GENERATED</text>
      </g>
    </svg>

    <div class="flow-strip" id="flow-strip">
      <span class="flow-node" data-nodes="1">SUBSCRIBER STATION</span><span class="flow-arrow">→</span>
      <span class="flow-node" data-nodes="1">TRAFFIC GENERATOR</span><span class="flow-arrow">→</span>
      <span class="flow-node" data-nodes="2">PACKET ARRIVAL</span><span class="flow-arrow">→</span>
      <span class="flow-node" data-nodes="3">SUBSCRIBER QUEUE</span><span class="flow-arrow">→</span>
      <span class="flow-node" data-nodes="4">MAC SCHEDULER</span><span class="flow-arrow">→</span>
      <span class="flow-node" data-nodes="5">FRAME TRANSMISSION</span><span class="flow-arrow">→</span>
      <span class="flow-node" data-nodes="6">TRANSMISSION RESULT</span>
    </div>
  </div>

  <div class="bottom-grid">
    <!-- 1. STAGE-BY-STAGE EXPLANATION -->
    <div class="card">
      <div class="card-header">
        <span class="card-title">Stage Explanation</span>
        <span class="stage-badge" id="exp-badge">STAGE 1 / 6</span>
      </div>
      <div class="explain-question">What is happening?</div>
      <div class="explain-headline" id="exp-summary"></div>
      <div class="explain-detail" id="exp-detail"></div>
      <div id="exp-outcome-wrap"></div>
    </div>

    <!-- 2. LIVE PACKET INFORMATION PANEL -->
    <div class="card">
      <div class="card-header">
        <span class="card-title">Live Packet Info</span>
        <span class="pill" id="info-status-pill">Recorded Event</span>
      </div>
      <table class="info-table" id="info-table">
        <tbody></tbody>
      </table>
    </div>

    <!-- 3. PACKET EVENT TIMELINE -->
    <div class="card">
      <div class="card-header">
        <span class="card-title">Packet Event Timeline</span>
        <span class="pill">Actual Timestamps</span>
      </div>
      <div class="timeline-list" id="timeline-list"></div>
    </div>
  </div>
</div>

<script>
(function() {{
  const DATA = {data_json};
  const classY = {{ voice: 130, video: 182, data: 234 }};
  const genY = {{ voice: 143, video: 189, data: 235 }};

  let currentStage = 1;
  let playing = false;
  let looping = false;
  let speed = 1;
  let animFrame = null;
  let autoTimer = null;
  let currentPos = getStageWaypoint(1);

  const btnPlay = document.getElementById("btn-play");
  const btnLoop = document.getElementById("btn-loop");
  const btnPrev = document.getElementById("btn-prev");
  const btnNext = document.getElementById("btn-next");
  const btnReset = document.getElementById("btn-reset");
  const speedBtns = document.querySelectorAll(".speed-btn");
  const stepPills = document.querySelectorAll(".step-pill");
  const flowNodes = document.querySelectorAll(".flow-node");
  const pktToken = document.getElementById("pkt-token");
  const pktPill = document.getElementById("pkt-pill");
  const pktDot = document.getElementById("pkt-dot");
  const pktIdTxt = document.getElementById("pkt-id-txt");
  const pktSizeTxt = document.getElementById("pkt-size-txt");
  const pktTagTxt = document.getElementById("pkt-tag-txt");

  function getStageWaypoint(stage) {{
    const kind = DATA.traffic_type;
    const outcome = DATA.outcome;
    if (stage === 1) return {{ x: 140, y: genY[kind] }};
    if (stage === 2) return {{ x: 268, y: 172 }};
    if (stage === 3) {{
      if (outcome === "Overflow drop") return {{ x: 511, y: 344 }};
      return {{ x: 458, y: classY[kind] }};
    }}
    if (stage === 4) {{
      if (outcome === "Overflow drop") return {{ x: 511, y: 344 }};
      if (outcome === "Backlog at end") return {{ x: 458, y: classY[kind] }};
      return {{ x: 725, y: 144 }};
    }}
    if (stage === 5) {{
      if (outcome === "Overflow drop") return {{ x: 511, y: 344 }};
      if (outcome === "Backlog at end") return {{ x: 458, y: classY[kind] }};
      return {{ x: 858, y: 172 }};
    }}
    // Stage 6
    if (outcome === "Overflow drop") return {{ x: 511, y: 344 }};
    if (outcome === "Backlog at end") return {{ x: 803, y: 344 }};
    return {{ x: 1086, y: 242 }};
  }}

  function easeInOutCubic(t) {{
    return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  }}

  function animateTokenTo(target, durationMs) {{
    if (animFrame) cancelAnimationFrame(animFrame);
    const startX = currentPos.x;
    const startY = currentPos.y;
    const dx = target.x - startX;
    const dy = target.y - startY;
    if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) {{
      currentPos = {{ ...target }};
      pktToken.setAttribute("transform", `translate(${{target.x.toFixed(1)}}, ${{target.y.toFixed(1)}})`);
      return;
    }}
    const startTime = performance.now();
    function tick(now) {{
      const elapsed = now - startTime;
      const t = Math.min(1, elapsed / durationMs);
      const e = easeInOutCubic(t);
      const nx = startX + dx * e;
      const ny = startY + dy * e;
      currentPos = {{ x: nx, y: ny }};
      pktToken.setAttribute("transform", `translate(${{nx.toFixed(1)}}, ${{ny.toFixed(1)}})`);
      if (t < 1) {{
        animFrame = requestAnimationFrame(tick);
      }}
    }}
    animFrame = requestAnimationFrame(tick);
  }}

  function renderSubQueueBlocks(groupId, count, color, highlightTop) {{
    const g = document.getElementById(groupId);
    g.innerHTML = "";
    const maxDraw = Math.min(count, 16);
    for (let i = 0; i < maxDraw; i++) {{
      const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      rect.setAttribute("x", String(i * 11.5));
      rect.setAttribute("y", "0");
      rect.setAttribute("width", "9");
      rect.setAttribute("height", "11");
      rect.setAttribute("rx", "2.5");
      const isHighlight = highlightTop && i === maxDraw - 1;
      rect.setAttribute("fill", isHighlight ? "#ffffff" : color);
      rect.setAttribute("fill-opacity", isHighlight ? "0.95" : "0.72");
      g.appendChild(rect);
    }}
    if (count > 16) {{
      const txt = document.createElementNS("http://www.w3.org/2000/svg", "text");
      txt.setAttribute("x", "188");
      txt.setAttribute("y", "9");
      txt.setAttribute("fill", "#94a3b8");
      txt.setAttribute("font-size", "9");
      txt.textContent = `+${{count - 16}}`;
      g.appendChild(txt);
    }}
  }}

  function setNodeHighlight(id, active, color) {{
    const el = document.getElementById(id);
    if (!el) return;
    el.setAttribute("stroke", active ? color : "rgba(148,163,184,0.22)");
    el.setAttribute("stroke-width", active ? "2.4" : "1.5");
  }}

  function updateLink(id, active, isDrop) {{
    const el = document.getElementById(id);
    if (!el) return;
    if (active) {{
      el.setAttribute("stroke", isDrop ? "#ef4444" : "#38bdf8");
      el.setAttribute("marker-end", isDrop ? "url(#arrowDrop)" : "url(#arrowActive)");
      el.classList.add("animated-link");
    }} else {{
      el.setAttribute("stroke", "#334155");
      el.setAttribute("marker-end", "url(#arrowHead)");
      el.classList.remove("animated-link");
    }}
  }}

  function updateInfoTable(stage) {{
    const tbody = document.querySelector("#info-table tbody");
    const outcome = DATA.outcome;
    const isTx = outcome === "Transmitted";

    let queueOccVal = `${{DATA.ss_queue_before_arrival}}/${{DATA.queue_limit}} (before arrival)`;
    if (stage >= 3) {{
      if (outcome === "Overflow drop") {{
        queueOccVal = `${{DATA.ss_queue_before_arrival}} -> ${{DATA.ss_queue_after_arrival}}/${{DATA.queue_limit}} (Full)`;
      }} else if (stage >= 5 && isTx) {{
        queueOccVal = `Arr ${{DATA.ss_queue_before_arrival}}->${{DATA.ss_queue_after_arrival}} · TX ${{DATA.tx_queue_before}}->${{DATA.tx_queue_after}}/${{DATA.queue_limit}}`;
      }} else if (stage === 6 && outcome === "Backlog at end") {{
        queueOccVal = `Arr ${{DATA.ss_queue_before_arrival}}->${{DATA.ss_queue_after_arrival}} · End ${{DATA.end_ss_total}}/${{DATA.queue_limit}}`;
      }} else {{
        queueOccVal = `${{DATA.ss_queue_before_arrival}} -> ${{DATA.ss_queue_after_arrival}}/${{DATA.queue_limit}}`;
      }}
    }}

    const outcomeColor = outcome === "Transmitted" ? "#34d399" : (outcome === "Overflow drop" ? "#f87171" : "#fbbf24");
    const rows = [
      ["Packet ID", `#${{DATA.packet_id.toLocaleString()}}`, [1]],
      ["Subscriber ID", DATA.subscriber_label, [1, 2]],
      ["Traffic class", `<span style="color:${{DATA.traffic_color}};">● ${{DATA.traffic_label}}</span>`, [1]],
      ["Packet size", `${{DATA.size_bytes.toLocaleString()}} B (${{DATA.size_bits.toLocaleString()}} b)`, [1]],
      ["Priority", `Level ${{DATA.priority}}`, [1, 4]],
      ["Arrival time", `${{DATA.arrival_time_s.toFixed(4)}} s`, [2]],
      ["Queue occupancy", queueOccVal, [3, 6]],
      ["Scheduler", `<span style="color:${{DATA.scheduler_color}};">${{DATA.scheduler}}</span>`, [4]],
      ["Frame number", isTx ? `Frame #${{DATA.frame}}` : "N/A", [5]],
      ["Transmission time", isTx ? `${{DATA.tx_end_s.toFixed(4)}} s (start ${{DATA.tx_start_s.toFixed(4)}} s)` : "N/A", [5]],
      ["Packet delay", isTx ? `${{DATA.delay_ms.toFixed(2)}} ms` : "N/A", [6]],
      ["Final status", `<span style="color:${{outcomeColor}};">${{outcome}}</span>`, [6]],
    ];

    tbody.innerHTML = rows.map(([param, val, stages]) => {{
      const hi = stages.includes(stage) ? "row-highlight" : "";
      return `<tr class="${{hi}}"><td class="param">${{param}}</td><td class="val">${{val}}</td></tr>`;
    }}).join("");

    const pill = document.getElementById("info-status-pill");
    pill.textContent = outcome;
    pill.style.borderColor = outcomeColor + "66";
    pill.style.color = outcomeColor;
  }}

  function updateTimeline(stage) {{
    const wrap = document.getElementById("timeline-list");
    wrap.innerHTML = DATA.timeline.map((item) => {{
      let cls = "tl-item";
      if (item.stage === stage) cls += " active";
      else if (item.stage > stage) cls += " future";
      const kindCls = item.kind === "measured" ? "tl-kind-measured" : "tl-kind-conceptual";
      const kindLabel = item.kind === "measured" ? "Measured" : "Conceptual";
      return `
        <div class="${{cls}}">
          <div class="tl-num">${{item.step}}</div>
          <div>
            <div class="tl-top">
              <span class="tl-time">${{item.time}}</span>
              <span class="tl-kind ${{kindCls}}">${{kindLabel}}</span>
            </div>
            <div class="tl-title">${{item.title}}</div>
            <div class="tl-note">${{item.note}}</div>
          </div>
        </div>
      `;
    }}).join("");
  }}

  function renderStage(stage, animate) {{
    currentStage = stage;
    const outcome = DATA.outcome;
    const kind = DATA.traffic_type;

    // Stepper & Conceptual strip
    stepPills.forEach((btn) => {{
      const s = Number(btn.dataset.stage);
      btn.classList.toggle("active", s === stage);
      btn.classList.toggle("done", s < stage);
    }});
    flowNodes.forEach((node) => {{
      const s = Number(node.dataset.nodes);
      node.classList.toggle("active", s === stage);
    }});
    btnPrev.disabled = stage <= 1;
    btnNext.disabled = stage >= 6;

    // Static metadata on SVG
    document.getElementById("svg-ss-id").textContent = DATA.subscriber_label;
    document.getElementById("svg-arrival-time").textContent = `t = ${{DATA.arrival_time_s.toFixed(4)}} s`;
    document.getElementById("svg-algo-name").textContent = DATA.scheduler;
    document.getElementById("svg-algo-bg").setAttribute("stroke", DATA.scheduler_color);
    document.getElementById("svg-sched-ring").setAttribute("stroke", DATA.scheduler_color);
    document.getElementById("svg-link-rate").textContent = `${{DATA.link_rate_mbps.toFixed(1)}} Mbps shared link`;
    document.getElementById("svg-frame-label").textContent = outcome === "Transmitted" ? `Frame #${{DATA.frame}}` : "Not TX";

    // Highlight traffic generator stream
    ["voice", "video", "data"].forEach((k) => {{
      const rect = document.querySelector(`#gen-${{k}} rect`);
      const isMine = k === kind;
      rect.setAttribute("stroke-width", isMine && stage === 1 ? "2.4" : "1.2");
      rect.setAttribute("fill", isMine && stage === 1 ? "rgba(56,189,248,0.12)" : "#091122");
    }});

    // Queue counts & bars per stage
    let qCounts = DATA.ss_class_before_arrival;
    let qTotal = DATA.ss_queue_before_arrival;
    let highlightKind = null;
    if (stage >= 3) {{
      if (stage >= 4 && outcome === "Transmitted") {{
        qCounts = stage >= 5 ? DATA.post_tx_classes : DATA.sched_classes;
        qTotal = stage >= 5 ? DATA.tx_queue_after : DATA.tx_queue_before;
      }} else {{
        qCounts = DATA.ss_class_after_arrival;
        qTotal = DATA.ss_queue_after_arrival;
        if (outcome !== "Overflow drop") highlightKind = kind;
      }}
    }}
    document.getElementById("svg-queue-occ").textContent = `${{qTotal}} / ${{DATA.queue_limit}}`;
    const pct = Math.min(1, qTotal / Math.max(1, DATA.queue_limit));
    const qBar = document.getElementById("svg-queue-bar");
    qBar.setAttribute("width", String((214 * pct).toFixed(1)));
    qBar.setAttribute("fill", pct >= 0.99 ? "#ef4444" : (pct >= 0.75 ? "#f59e0b" : "#38bdf8"));
    document.getElementById("svg-queue-delta").textContent =
      stage < 3
        ? `Before arrival: ${{DATA.ss_queue_before_arrival}}/${{DATA.queue_limit}} pkts`
        : (outcome === "Overflow drop"
            ? `Rejected: Queue full (${{DATA.ss_queue_after_arrival}}/${{DATA.queue_limit}})`
            : `Arrival: ${{DATA.ss_queue_before_arrival}} -> ${{DATA.ss_queue_after_arrival}}/${{DATA.queue_limit}} pkts`);

    renderSubQueueBlocks("q-blocks-voice", qCounts.voice, "#f43f5e", highlightKind === "voice");
    renderSubQueueBlocks("q-blocks-video", qCounts.video, "#3b82f6", highlightKind === "video");
    renderSubQueueBlocks("q-blocks-data", qCounts.data, "#10b981", highlightKind === "data");
    document.getElementById("q-cnt-voice").textContent = `${{qCounts.voice}} pkts`;
    document.getElementById("q-cnt-video").textContent = `${{qCounts.video}} pkts`;
    document.getElementById("q-cnt-data").textContent = `${{qCounts.data}} pkts`;

    // Competing queues in MAC Scheduler
    const wc = DATA.waiting_classes;
    document.getElementById("svg-wait-voice").textContent = `Voice: ${{wc.voice}}`;
    document.getElementById("svg-wait-video").textContent = `Video: ${{wc.video}}`;
    document.getElementById("svg-wait-data").textContent = `Data: ${{wc.data}}`;
    document.getElementById("svg-wait-ss").textContent = `${{DATA.active_ss_count}} SS`;

    // Frame capacity bar
    const fCap = Math.max(1, DATA.frame_capacity_bits);
    const fHdr = document.getElementById("svg-frame-hdr");
    const fBefore = document.getElementById("svg-frame-before");
    const fPkt = document.getElementById("svg-frame-pkt");
    const fBits = document.getElementById("svg-frame-bits");
    if (outcome === "Transmitted" && stage >= 5) {{
      const wBefore = 204 * Math.min(1, DATA.frame_used_bits_before / fCap);
      const wPkt = 204 * Math.min(1 - Math.min(1, DATA.frame_used_bits_before / fCap), DATA.size_bits / fCap);
      fHdr.textContent = `MAC Frame #${{DATA.frame}}`;
      fBefore.setAttribute("width", wBefore.toFixed(1));
      fPkt.setAttribute("x", (920 + wBefore).toFixed(1));
      fPkt.setAttribute("width", Math.max(2, wPkt).toFixed(1));
      fBits.textContent = `${{DATA.frame_used_bits_after.toLocaleString()}} / ${{fCap.toLocaleString()}} bits`;
    }} else {{
      fHdr.textContent = outcome === "Transmitted" ? `MAC Frame #${{DATA.frame}} (pending)` : "MAC Frame: N/A";
      fBefore.setAttribute("width", "0");
      fPkt.setAttribute("width", "0");
      fBits.textContent = outcome === "Transmitted" ? `0 / ${{fCap.toLocaleString()}} bits` : "No frame assigned";
    }}

    // Result box & docks
    const resBox = document.getElementById("box-result");
    const resTitle = document.getElementById("svg-result-title");
    const resSub = document.getElementById("svg-result-sub");
    const dropBox = document.getElementById("box-drop");
    const dropSub = document.getElementById("svg-drop-sub");
    const blBox = document.getElementById("box-backlog");
    const blSub = document.getElementById("svg-backlog-sub");

    dropBox.setAttribute("stroke", outcome === "Overflow drop" && stage >= 3 ? "#ef4444" : "rgba(239,68,68,0.25)");
    dropSub.textContent = outcome === "Overflow drop" && stage >= 3 ? `Dropped: ${{DATA.drop_reason}}` : "Buffer admission check";
    blBox.setAttribute("stroke", outcome === "Backlog at end" && stage >= 5 ? "#f59e0b" : "rgba(245,158,11,0.25)");
    blSub.textContent = outcome === "Backlog at end" && stage >= 5 ? `Queued pos #${{DATA.backlog_position}} at t=${{DATA.duration_s}}s` : "Admitted, queued at end";

    if (stage < 6) {{
      resBox.setAttribute("stroke", "rgba(148,163,184,0.22)");
      resTitle.textContent = stage === 5 && outcome === "Transmitted" ? "Serializing..." : "In Progress...";
      resTitle.setAttribute("fill", "#e2e8f0");
      resSub.textContent = `Stage ${{stage}} of 6`;
    }} else if (outcome === "Transmitted") {{
      resBox.setAttribute("stroke", "#10b981");
      resTitle.textContent = "TRANSMITTED";
      resTitle.setAttribute("fill", "#34d399");
      resSub.textContent = `${{DATA.tx_end_s.toFixed(4)}}s · ${{DATA.delay_ms.toFixed(1)}}ms`;
    }} else if (outcome === "Overflow drop") {{
      resBox.setAttribute("stroke", "#ef4444");
      resTitle.textContent = "DROPPED";
      resTitle.setAttribute("fill", "#f87171");
      resSub.textContent = "Queue overflow";
    }} else {{
      resBox.setAttribute("stroke", "#f59e0b");
      resTitle.textContent = "BACKLOG";
      resTitle.setAttribute("fill", "#fbbf24");
      resSub.textContent = "Queued at end";
    }}

    // Node & link highlights
    setNodeHighlight("box-ss", stage <= 2, "#38bdf8");
    setNodeHighlight("box-queue", stage === 3 || (stage >= 4 && outcome === "Backlog at end"), outcome === "Overflow drop" ? "#ef4444" : "#38bdf8");
    setNodeHighlight("box-sched", stage === 4 && outcome === "Transmitted", DATA.scheduler_color);
    setNodeHighlight("box-bs", stage >= 5 && outcome === "Transmitted", "#10b981");

    updateLink("link-arrival", stage === 2, false);
    updateLink("link-sched", stage === 4 && outcome === "Transmitted", false);
    updateLink("link-tx", stage === 5 && outcome === "Transmitted", false);
    updateLink("link-drop", stage >= 3 && outcome === "Overflow drop", true);

    // Packet token styling & position
    pktIdTxt.textContent = `#${{DATA.packet_id}}`;
    pktSizeTxt.textContent = `${{DATA.size_bytes}} B`;
    let borderCol = DATA.traffic_color;
    let tagLabel = "GENERATED";
    if (stage === 2) tagLabel = "ARRIVING";
    else if (stage === 3) {{
      tagLabel = outcome === "Overflow drop" ? "DROPPED!" : "ADMITTED";
      if (outcome === "Overflow drop") borderCol = "#ef4444";
    }} else if (stage === 4) {{
      tagLabel = outcome === "Transmitted" ? "SELECTED" : (outcome === "Overflow drop" ? "DROPPED" : "QUEUED");
      if (outcome === "Overflow drop") borderCol = "#ef4444";
      else if (outcome === "Backlog at end") borderCol = "#f59e0b";
    }} else if (stage === 5) {{
      tagLabel = outcome === "Transmitted" ? `FRAME #${{DATA.frame}}` : (outcome === "Overflow drop" ? "NOT SENT" : "WAITING");
      if (outcome === "Overflow drop") borderCol = "#ef4444";
      else if (outcome === "Backlog at end") borderCol = "#f59e0b";
    }} else if (stage === 6) {{
      tagLabel = outcome === "Transmitted" ? "DELIVERED" : (outcome === "Overflow drop" ? "OVERFLOW" : "BACKLOG");
      borderCol = outcome === "Transmitted" ? "#10b981" : (outcome === "Overflow drop" ? "#ef4444" : "#f59e0b");
    }}
    pktPill.setAttribute("stroke", borderCol);
    pktDot.setAttribute("fill", DATA.traffic_color);
    pktTagTxt.textContent = tagLabel;

    const target = getStageWaypoint(stage);
    if (animate) {{
      animateTokenTo(target, Math.round(700 / speed));
    }} else {{
      currentPos = {{ ...target }};
      pktToken.setAttribute("transform", `translate(${{target.x}}, ${{target.y}})`);
    }}

    // Stage explanation card
    const stageData = DATA.stages[stage - 1];
    document.getElementById("exp-badge").textContent = `STAGE ${{stage}} / 6 · ${{stageData.name.toUpperCase()}}`;
    document.getElementById("exp-summary").textContent = stageData.summary;
    document.getElementById("exp-detail").textContent = stageData.detail;

    const outWrap = document.getElementById("exp-outcome-wrap");
    if (stage === 6) {{
      const cls = outcome === "Transmitted" ? "outcome-tx" : (outcome === "Overflow drop" ? "outcome-drop" : "outcome-backlog");
      const icon = outcome === "Transmitted" ? "✓" : (outcome === "Overflow drop" ? "✕" : "◷");
      const msg = outcome === "Transmitted"
        ? `Delivered at ${{DATA.tx_end_s.toFixed(4)}} s · Delay ${{DATA.delay_ms.toFixed(2)}} ms`
        : (outcome === "Overflow drop" ? `Rejected on arrival (${{DATA.drop_reason}})` : `Admitted, still queued at end (${{DATA.duration_s.toFixed(2)}} s)`);
      outWrap.innerHTML = `<div class="outcome-banner ${{cls}}"><span>${{icon}}</span><span>${{outcome}}: ${{msg}}</span></div>`;
    }} else {{
      outWrap.innerHTML = "";
    }}

    updateInfoTable(stage);
    updateTimeline(stage);
  }}

  function stopAutoPlay() {{
    playing = false;
    if (autoTimer) clearTimeout(autoTimer);
    autoTimer = null;
    btnPlay.textContent = "▶ Play";
  }}

  function scheduleNextTick() {{
    if (!playing) return;
    if (currentStage >= 6) {{
      if (looping) {{
        autoTimer = setTimeout(() => {{
          if (!playing) return;
          renderStage(1, false);
          scheduleNextTick();
        }}, Math.round(1400 / speed));
      }} else {{
        stopAutoPlay();
      }}
      return;
    }}
    const delay = Math.round(1750 / speed);
    autoTimer = setTimeout(() => {{
      if (!playing) return;
      if (currentStage < 6) {{
        renderStage(currentStage + 1, true);
        scheduleNextTick();
      }} else if (looping) {{
        scheduleNextTick();
      }} else {{
        stopAutoPlay();
      }}
    }}, delay);
  }}

  btnLoop.addEventListener("click", () => {{
    looping = !looping;
    btnLoop.classList.toggle("btn-primary", looping);
  }});

  btnPlay.addEventListener("click", () => {{
    if (playing) {{
      stopAutoPlay();
    }} else {{
      if (currentStage >= 6) renderStage(1, false);
      playing = true;
      btnPlay.textContent = "⏸ Pause";
      scheduleNextTick();
    }}
  }});

  btnPrev.addEventListener("click", () => {{
    stopAutoPlay();
    if (currentStage > 1) renderStage(currentStage - 1, true);
  }});

  btnNext.addEventListener("click", () => {{
    stopAutoPlay();
    if (currentStage < 6) renderStage(currentStage + 1, true);
  }});

  btnReset.addEventListener("click", () => {{
    stopAutoPlay();
    renderStage(1, true);
  }});

  speedBtns.forEach((btn) => {{
    btn.addEventListener("click", () => {{
      speed = Number(btn.dataset.speed);
      speedBtns.forEach((b) => b.classList.toggle("active", b === btn));
      if (playing) {{
        if (autoTimer) clearTimeout(autoTimer);
        scheduleNextTick();
      }}
    }});
  }});

  stepPills.forEach((btn) => {{
    btn.addEventListener("click", () => {{
      stopAutoPlay();
      renderStage(Number(btn.dataset.stage), true);
    }});
  }});

  renderStage(1, false);
  if ({autoplay_js}) {{
    playing = true;
    btnPlay.textContent = "⏸ Pause";
    setTimeout(() => {{
      if (playing && currentStage === 1) {{
        renderStage(2, true);
        scheduleNextTick();
      }}
    }}, 380);
  }}
}})();
</script>
</body>
</html>
"""
    if hasattr(st, "iframe"):
        st.iframe(html_doc, width="stretch", height=height)
    else:
        components.html(html_doc, height=height, scrolling=True)


def render_comparison_animation(payload: Dict[str, Any], height: int = 860, autoplay: bool = True) -> None:
    """Render synchronized 4-scheduler packet-flow comparison for the same packet ID."""
    data_json = _safe_json(payload)
    autoplay_js = "true" if autoplay else "false"
    scen = html.escape(str(payload["scenario"]))
    pkt_id = int(payload["packet_id"])
    ss_label = html.escape(str(payload["subscriber_label"]))
    traffic_label = html.escape(str(payload["traffic_label"]))
    traffic_color = html.escape(str(payload["traffic_color"]))
    size_bytes = int(payload["size_bytes"])
    arr_t = float(payload["arrival_time_s"])
    insight = html.escape(str(payload["comparison_insight"]))

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>{_SHARED_CSS}</style>
</head>
<body>
<div class="shell">
  <div class="toolbar">
    <div class="title-group">
      <span class="title-main">4-Scheduler Comparison (Same Packet ID)</span>
      <span class="pill pill-model">WiMAX-Inspired MAC-Level Model</span>
      <span class="pill" style="border-color:{traffic_color}66;color:#f8fafc;">
        <span class="pill-dot" style="background:{traffic_color};"></span>
        PKT #{pkt_id:,} · {ss_label} · {traffic_label} · {size_bytes:,} B · t={arr_t:.4f}s
      </span>
      <span class="pill">{scen}</span>
    </div>
    <div class="controls">
      <button class="btn" id="cmp-prev">⏮ Prev</button>
      <button class="btn btn-primary" id="cmp-play">▶ Play</button>
      <button class="btn" id="cmp-next">Next ⏭</button>
      <button class="btn" id="cmp-reset">↺ Reset</button>
      <button class="btn" id="cmp-loop" title="Loop animation continuously">🔁 Loop</button>
      <div class="speed-group">
        <button class="speed-btn" data-speed="0.5">0.5x</button>
        <button class="speed-btn active" data-speed="1">1x</button>
        <button class="speed-btn" data-speed="2">2x</button>
      </div>
    </div>
  </div>

  <div class="stepper" id="cmp-stepper">
    <button class="step-pill active" data-stage="1"><div class="step-num">Stage 1</div><div class="step-name">Generation</div></button>
    <button class="step-pill" data-stage="2"><div class="step-num">Stage 2</div><div class="step-name">Arrival</div></button>
    <button class="step-pill" data-stage="3"><div class="step-num">Stage 3</div><div class="step-name">Queue Check</div></button>
    <button class="step-pill" data-stage="4"><div class="step-num">Stage 4</div><div class="step-name">Scheduling</div></button>
    <button class="step-pill" data-stage="5"><div class="step-num">Stage 5</div><div class="step-name">Frame TX</div></button>
    <button class="step-pill" data-stage="6"><div class="step-num">Stage 6</div><div class="step-name">Outcome</div></button>
  </div>

  <div class="canvas-wrap">
    <svg class="network-svg" id="cmp-svg" viewBox="0 0 1120 382" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <filter id="cmpGlow" x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation="3.5" result="blur" />
          <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
      </defs>
      <!-- Column Headers -->
      <text x="210" y="22" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">TRAFFIC GEN</text>
      <text x="415" y="22" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">SUBSCRIBER QUEUE</text>
      <text x="650" y="22" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">MAC SCHEDULER</text>
      <text x="900" y="22" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">BASE STATION (BS)</text>
      <text x="1088" y="22" text-anchor="end" fill="#94a3b8" font-size="10" font-weight="700" letter-spacing="0.08em">OUTCOME</text>
      <g id="cmp-lanes"></g>
    </svg>
  </div>

  <div class="insight-bar"><strong>Shared Trace Comparison:</strong> {insight}</div>

  <div class="lane-grid" id="cmp-cards"></div>
</div>

<script>
(function() {{
  const DATA = {data_json};
  const laneYs = [68, 152, 236, 320];
  let stage = 1;
  let playing = false;
  let looping = false;
  let speed = 1;
  let timer = null;
  let raf = null;
  const currentXs = [210, 210, 210, 210];

  const lanesG = document.getElementById("cmp-lanes");
  const cardsEl = document.getElementById("cmp-cards");
  const btnPlay = document.getElementById("cmp-play");
  const btnPrev = document.getElementById("cmp-prev");
  const btnNext = document.getElementById("cmp-next");
  const btnReset = document.getElementById("cmp-reset");
  const btnLoop = document.getElementById("cmp-loop");
  const stepPills = document.querySelectorAll("#cmp-stepper .step-pill");
  const speedBtns = document.querySelectorAll(".speed-btn");

  function outcomeStyle(outcome) {{
    if (outcome === "Transmitted") return {{ color: "#34d399", bg: "rgba(16,185,129,0.14)", border: "rgba(16,185,129,0.4)" }};
    if (outcome === "Overflow drop") return {{ color: "#f87171", bg: "rgba(239,68,68,0.14)", border: "rgba(239,68,68,0.4)" }};
    return {{ color: "#fbbf24", bg: "rgba(245,158,11,0.14)", border: "rgba(245,158,11,0.4)" }};
  }}

  function buildStaticLanes() {{
    lanesG.innerHTML = "";
    cardsEl.innerHTML = "";
    DATA.lanes.forEach((lane, idx) => {{
      const y = laneYs[idx];
      const st = outcomeStyle(lane.outcome);

      // SVG lane backdrop: static node labels sit in upper band (y - 16), animated token travels along lower track (y + 18)
      const row = document.createElementNS("http://www.w3.org/2000/svg", "g");
      row.innerHTML = `
        <rect x="16" y="${{y - 34}}" width="1088" height="72" rx="12" fill="#0c162b" stroke="rgba(148,163,184,0.16)" />
        <rect x="16" y="${{y - 34}}" width="6" height="72" rx="3" fill="${{lane.scheduler_color}}" />
        <text x="34" y="${{y - 6}}" fill="#f8fafc" font-size="13" font-weight="700">${{lane.scheduler}}</text>
        <text x="34" y="${{y + 12}}" fill="#94a3b8" font-size="10">${{DATA.subscriber_label}} · ${{DATA.traffic_label}}</text>

        <line x1="210" y1="${{y + 18}}" x2="900" y2="${{y + 18}}" stroke="#26344f" stroke-width="3" stroke-dasharray="5 5" />

        <rect x="176" y="${{y - 24}}" width="68" height="22" rx="6" fill="#091122" stroke="rgba(56,189,248,0.35)" />
        <text x="210" y="${{y - 9}}" text-anchor="middle" fill="#7dd3fc" font-size="9.5" font-weight="700">GEN</text>

        <rect x="366" y="${{y - 24}}" width="98" height="22" rx="6" fill="#091122" stroke="rgba(148,163,184,0.28)" />
        <text x="415" y="${{y - 9}}" text-anchor="middle" fill="#cbd5e1" font-size="9.5" font-weight="600">SS Q: ${{lane.ss_queue_after}}/${{lane.queue_limit}}</text>

        <rect x="595" y="${{y - 24}}" width="110" height="22" rx="6" fill="#091122" stroke="${{lane.scheduler_color}}77" />
        <text x="650" y="${{y - 9}}" text-anchor="middle" fill="#f8fafc" font-size="9.5" font-weight="700">${{lane.scheduler}}</text>

        <rect x="860" y="${{y - 24}}" width="80" height="22" rx="6" fill="#091122" stroke="rgba(16,185,129,0.35)" />
        <text x="900" y="${{y - 9}}" text-anchor="middle" fill="#6ee7b7" font-size="9.5" font-weight="700">BS</text>

        <text id="cmp-res-${{idx}}" x="1086" y="${{y + 6}}" text-anchor="end" fill="${{st.color}}" font-size="11.5" font-weight="700">Pending</text>

        <g id="cmp-tok-${{idx}}" transform="translate(210, ${{y + 18}})" filter="url(#cmpGlow)">
          <rect x="-26" y="-11" width="52" height="22" rx="7" fill="#0f172a" stroke="${{DATA.traffic_color}}" stroke-width="2.2" />
          <circle cx="-15" cy="0" r="3.8" fill="${{DATA.traffic_color}}" />
          <text x="-7" y="3.5" fill="#ffffff" font-size="9.5" font-weight="700">#${{DATA.packet_id}}</text>
        </g>
      `;
      lanesG.appendChild(row);

      // Detail Card below (includes both packet outcome and scenario-level scheduler metrics)
      const frameStr = lane.frame !== null ? `Frame #${{lane.frame}}` : "N/A";
      const txStr = lane.tx_end_s !== null ? `${{lane.tx_end_s.toFixed(4)}} s` : "N/A";
      const delayStr = lane.delay_ms !== null ? `${{lane.delay_ms.toFixed(2)}} ms` : "N/A";
      const sm = lane.scenario_metrics;
      const metricsHtml = sm ? `
          <div class="lane-row"><span>Scenario Throughput</span><span style="color:${{lane.scheduler_color}};">${{sm.throughput_mbps.toFixed(3)}} Mbps</span></div>
          <div class="lane-row"><span>Scenario Avg Delay</span><span>${{sm.average_delay_ms.toFixed(2)}} ms</span></div>
          <div class="lane-row"><span>Scenario Loss / Fair</span><span>${{sm.packet_loss_percent.toFixed(2)}}% · ${{sm.jain_fairness.toFixed(3)}}</span></div>
      ` : "";
      cardsEl.innerHTML += `
        <div class="lane-card" style="border-top: 3px solid ${{lane.scheduler_color}};">
          <div class="lane-card-title">
            <span>${{lane.scheduler}}</span>
            <span class="pill" style="color:${{st.color}};border-color:${{st.border}};background:${{st.bg}};">${{lane.outcome}}</span>
          </div>
          <div class="lane-row"><span>Frame</span><span>${{frameStr}}</span></div>
          <div class="lane-row"><span>TX completion</span><span>${{txStr}}</span></div>
          <div class="lane-row"><span>Packet delay</span><span>${{delayStr}}</span></div>
          <div class="lane-row"><span>Queue info</span><span>${{lane.queue_info}}</span></div>
          ${{metricsHtml}}
          <div class="lane-decision"><strong>Decision:</strong> ${{lane.decision}}</div>
        </div>
      `;
    }});
  }}

  function targetXFor(lane, stg) {{
    if (stg === 1) return 210;
    if (stg === 2) return 325;
    if (stg === 3) return 415;
    if (stg === 4) {{
      if (lane.outcome === "Overflow drop") return 415;
      if (lane.outcome === "Backlog at end") return 415;
      return 650;
    }}
    if (stg === 5) {{
      if (lane.outcome === "Overflow drop") return 415;
      if (lane.outcome === "Backlog at end") return 415;
      return 800;
    }}
    if (lane.outcome === "Transmitted") return 900;
    return 415;
  }}

  function renderCmpStage(newStage, animate) {{
    stage = newStage;
    stepPills.forEach((p) => {{
      const s = Number(p.dataset.stage);
      p.classList.toggle("active", s === stage);
      p.classList.toggle("done", s < stage);
    }});
    btnPrev.disabled = stage <= 1;
    btnNext.disabled = stage >= 6;

    const starts = [...currentXs];
    const targets = DATA.lanes.map((lane) => targetXFor(lane, stage));

    DATA.lanes.forEach((lane, idx) => {{
      const resTxt = document.getElementById(`cmp-res-${{idx}}`);
      const tokRect = document.querySelector(`#cmp-tok-${{idx}} rect`);
      const st = outcomeStyle(lane.outcome);
      if (stage < 6) {{
        resTxt.textContent = stage >= 3 && lane.outcome === "Overflow drop" ? "Dropped (Full)" : `Stage ${{stage}}/6`;
        resTxt.setAttribute("fill", lane.outcome === "Overflow drop" && stage >= 3 ? "#f87171" : "#94a3b8");
      }} else {{
        resTxt.textContent = lane.outcome === "Transmitted"
          ? `Sent · ${{lane.delay_ms.toFixed(1)}} ms`
          : lane.outcome;
        resTxt.setAttribute("fill", st.color);
      }}
      if (stage >= 3 && lane.outcome === "Overflow drop") tokRect.setAttribute("stroke", "#ef4444");
      else if (stage >= 5 && lane.outcome === "Backlog at end") tokRect.setAttribute("stroke", "#f59e0b");
      else if (stage === 6 && lane.outcome === "Transmitted") tokRect.setAttribute("stroke", "#10b981");
      else tokRect.setAttribute("stroke", DATA.traffic_color);
    }});

    if (!animate) {{
      DATA.lanes.forEach((_, idx) => {{
        currentXs[idx] = targets[idx];
        document.getElementById(`cmp-tok-${{idx}}`).setAttribute("transform", `translate(${{targets[idx]}}, ${{laneYs[idx] + 18}})`);
      }});
      return;
    }}
    if (raf) cancelAnimationFrame(raf);
    const dur = Math.round(650 / speed);
    const t0 = performance.now();
    function tick(now) {{
      const t = Math.min(1, (now - t0) / dur);
      const e = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
      DATA.lanes.forEach((_, idx) => {{
        const nx = starts[idx] + (targets[idx] - starts[idx]) * e;
        currentXs[idx] = nx;
        document.getElementById(`cmp-tok-${{idx}}`).setAttribute("transform", `translate(${{nx.toFixed(1)}}, ${{laneYs[idx] + 18}})`);
      }});
      if (t < 1) raf = requestAnimationFrame(tick);
    }}
    raf = requestAnimationFrame(tick);
  }}

  function stopPlay() {{
    playing = false;
    if (timer) clearTimeout(timer);
    timer = null;
    btnPlay.textContent = "▶ Play";
  }}

  function tickNext() {{
    if (!playing) return;
    if (stage >= 6) {{
      if (looping) {{
        timer = setTimeout(() => {{
          if (!playing) return;
          renderCmpStage(1, false);
          tickNext();
        }}, Math.round(1400 / speed));
      }} else {{
        stopPlay();
      }}
      return;
    }}
    timer = setTimeout(() => {{
      if (!playing) return;
      if (stage < 6) {{
        renderCmpStage(stage + 1, true);
        tickNext();
      }} else if (looping) {{
        tickNext();
      }} else stopPlay();
    }}, Math.round(1700 / speed));
  }}

  btnLoop.addEventListener("click", () => {{
    looping = !looping;
    btnLoop.classList.toggle("btn-primary", looping);
  }});

  btnPlay.addEventListener("click", () => {{
    if (playing) stopPlay();
    else {{
      if (stage >= 6) renderCmpStage(1, false);
      playing = true;
      btnPlay.textContent = "⏸ Pause";
      tickNext();
    }}
  }});
  btnPrev.addEventListener("click", () => {{ stopPlay(); if (stage > 1) renderCmpStage(stage - 1, true); }});
  btnNext.addEventListener("click", () => {{ stopPlay(); if (stage < 6) renderCmpStage(stage + 1, true); }});
  btnReset.addEventListener("click", () => {{ stopPlay(); renderCmpStage(1, true); }});
  stepPills.forEach((p) => p.addEventListener("click", () => {{ stopPlay(); renderCmpStage(Number(p.dataset.stage), true); }}));
  speedBtns.forEach((b) => b.addEventListener("click", () => {{
    speed = Number(b.dataset.speed);
    speedBtns.forEach((x) => x.classList.toggle("active", x === b));
    if (playing) {{ if (timer) clearTimeout(timer); tickNext(); }}
  }}));

  buildStaticLanes();
  renderCmpStage(1, false);
  if ({autoplay_js}) {{
    playing = true;
    btnPlay.textContent = "⏸ Pause";
    setTimeout(() => {{
      if (playing && stage === 1) {{
        renderCmpStage(2, true);
        tickNext();
      }}
    }}, 380);
  }}
}})();
</script>
</body>
</html>
"""
    if hasattr(st, "iframe"):
        st.iframe(html_doc, width="stretch", height=height)
    else:
        components.html(html_doc, height=height, scrolling=True)
