# Legacy kanban page — archived 2026-07-20, restored 2026-07-23

The legendary Phase 4.3 v4 kanban (this file's neighbour) was destroyed by
the Phase 28 rebuild (commit `1311bfff5`, 2026-07-20) and replaced with a
persistent boards/columns/cards model that did not match the user's mental
model — it surfaced only category listings and ignored the real crew/agent/task
data already in the DB.

The previous read-only aggregator (Phase 1, 5 hard-coded columns derived from
crews/agents/tasks/kickoffs status strings) was never archived separately; the
file in this directory is the Phase 4.3 legend (drag-and-drop + burndown +
throughput + heatmap + scheduler-strip + detail-drawer + auto-refresh).

The live `../page.tsx` is again the Phase 4.3 legend, restored from git commit
`d92a7af55` on 2026-07-23. The duplicate `page.tsx.legacy_crews_kickoffs_aggregator`
file (a wrongly-named copy of the legend) was removed in the same cleanup pass.
