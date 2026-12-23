# Agent Data Studio: user guide

**[Tiếng Việt](GUIDE.vi.md) · [English](GUIDE.md)**

## When to use it

Data analysis with an AI agent: looking at a CSV or Excel source, asking business questions, designing a data model, and building Power BI reports. Power BI Desktop is needed only for Desktop work, which requires Windows.

## Start

1. Install by following [INSTALL.md](INSTALL.md) (or paste the install prompt from the [README](README.md) into your AI app).
2. Restart the app in the repository folder.
3. Try the sample: ask the agent to read `samples/sales-demo.csv`, check data quality and calculate revenue by month.

A step-by-step starter in Vietnamese is in [START-HERE.md](START-HERE.md).

## What to ask for

| You want | Ask for |
|---|---|
| Understand a source and the business need | data discovery |
| Sample data for a demo | data mockup |
| Tables, relationships, DAX | Power BI modelling |
| Page layout and visuals | report design, then report build |
| Check numbers or an existing report | analysis or review |
| Publish to Microsoft Fabric | publish (each step is confirmed with you; not yet tried on a real Fabric workspace) |

## Your data

Queries have row limits, a DAX policy and an audit log. These reduce accidental disclosure; access rights to the data stay your responsibility. Do not put personal data or passwords in Git.

## Folders created at install

The installer prepares the `workspaces/` station with `projects/`, `knowledge/`, `outputs/`, `state/` and local settings. Git ignores the whole folder. To use a station elsewhere, set `ADS_DATA` to its path before installing. With OpcOS, the station is resolved from `OPCOS_WORKSPACES` and `workspace.station.json`.
