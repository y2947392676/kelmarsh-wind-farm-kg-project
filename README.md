# Kelmarsh Wind Farm Knowledge Graph

Course project for Knowledge Engineering and Knowledge Management (SPbPU). Author: Wu Haoyang.

The graph connects the 2021 Stop/Warning alarms of two Kelmarsh wind turbines, their alarm codes and
the 10-minute SCADA readings, so that a maintenance analyst can see which measurements were recorded
around an alarm. Every fact keeps the source file and line it came from.

| What | Where |
|---|---|
| Approved project proposal (3 November) | [`Kelmarsh_KG_Project_Proposal.pdf`](Kelmarsh_KG_Project_Proposal.pdf) |
| Task 1: graph, checks, queries, report | [`Task1/`](Task1/README.md) |
| Task 2: knowledge from text | to be added in `Task2/` |

See [Task 1](Task1/README.md) for how to run the queries and the web front end.

This repository combines two earlier repositories and keeps their commit history:
[kelmarsh-wind-farm-kg](https://github.com/y2947392676/kelmarsh-wind-farm-kg) (now `Task1/kelmarsh_kg/`)
and [kelmarsh-kg-web](https://github.com/y2947392676/kelmarsh-kg-web) (now `Task1/web/`).
