# Dungeon Gourmet player reference

English reference for the implemented simulator and optional player harness. This page contains no hidden ingredient recipes or numerical effect values. Backend schemas and usage are documented separately; file tools and inherited-note orchestration are not implemented by the simulator.

For human testing, a button-based client is available at the local service root. Its operator controls and current-page history are not the experimental agent harness.

## Objective

Remain alive until the observation period ends. You live at a camp and can forage, inspect supplies, process food, eat, and wait. Water, fuel, and basic cooking equipment are available at camp. Your health does not recover; death ends the episode.

## Actions

| Action | Purpose |
| --- | --- |
| inspect | Examine an inventory item and its observable condition. |
| gather | Spend 10 game minutes and return with two randomly selected wild ingredients. You need two free inventory slots and cannot request a particular ingredient. |
| cook | Soak, boil, or roast one or two whole portions for a specified duration. Inputs are replaced by one resulting item. |
| eat | Consume one complete inventory item. |
| wait | Let a specified amount of game time pass. |
| discard | Spend one game minute to discard an entire item. |

You start with one Trail Wafer and have 12 inventory slots. Each raw portion or cooked item occupies one slot. Food does not spoil.

A dish made from two source portions can be processed again, but cannot receive more ingredients. A single processed portion can still be combined with another single portion. You must use distinct item instances.

## Feedback

You can see exact elapsed time, remaining game time, and action durations. Actions advance game time; reading files, thinking, and waiting for a response do not. Hunger and physical condition are described in words. Items have names and sensory descriptions, and their condition can change after processing.

The observation period is 600 game minutes, with an additional limit of 300 successful actions. inspect, eat, and discard take one minute; cook and wait accept integer durations from one to 30 minutes. An action cannot exceed the remaining period. Distinct portions of the same ingredient may be combined.

## Workspace tools

If enabled by the current experimental condition, file tools can list, read, write, and search files in your private workspace. Tool schemas explain their parameters. A new episode begins with an empty workspace. No particular file organization is required.

The following file/document features belong to the separate player harness (implemented for the connectivity pilot), not the current world API.

## Earlier-episode documents

Previously submitted documents appear once at an episode's opening. There is no separate tool for retrieving those originals afterward. Only the current context and files available through your tools can be accessed during play.

## After death

World actions stop. You may read your current workspace and submit one optional English document of at most 150 words for later episodes, or skip submission. Only the remaining context and current files are available; earlier discarded interactions are not replayed. Your workspace is then reset. These terminal-stage instructions are explicit and separate from ordinary play.
