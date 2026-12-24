# Testing a skill with fresh subagents

*Last updated: 2026-12-24 (skills audit fixes: which models run the tests; hub card q612 A, bead claude-code-9ui9); 2026-12-22 (moved here from the superpowers plugin, version 3.6.2, `testing-skills-with-subagents`, when Xiao kept that plugin off; hub card q480-superpowers-leftovers A, bead claude-code-k7et.7)*

The one owner of the method. `skillforge` (pre-deploy test), `skill-edit` (Test if material) and `verify-harness` (skill-authoring lane, check 3) point here.

**Core rule:** if you did not watch an agent get it wrong without the change, you do not know the change fixes anything.

**Models:** `model-and-subagent-routing` Step 1, row "Fresh-reader test of a skill". Name the model when you launch the tester; otherwise it takes the session's.

## Which test

| The change is | Run |
|---|---|
| A description, trigger or boundary | Trigger test |
| A rule an agent is tempted to skip (a gate, a check, an approval) | Pressure test |
| New steps or a new mode | Trigger test, then one realistic task followed step by step |
| Pure reference text or a wording tweak | Neither |

## Trigger test

1. Write the phrases first, before the edit: 3 or more a real user would type that should fire the skill, and 2 or more that belong to its nearest neighbours and must not.
2. Give each phrase to a fresh subagent or headless chat with the live skill list. Give the task only, never the diagnosis or the expected skill.
3. Run the old version too when shortening or rewording, so a miss that was already there is not blamed on the edit.
4. Record which skill fired. Report counts (7 of 7), and quote any wrong route.
5. On a miss, fix the description and rerun every phrase, not only the one that failed.

## Pressure test

1. **Red, without the rule.** Run the scenario with the rule absent. Write down the choice and the excuse word for word.
2. **Green, with the rule.** Write only what answers those excuses. Rerun the same scenario.
3. **Close holes.** For each new excuse, add an explicit "no" in the rule, a row in the skill's excuse table, or a red-flag line. Rerun until no new excuse appears, inside the round budget (`verify-harness`, "Proportionality").

A good scenario:
- combines 3 or more pressures: time, work already spent, someone senior saying skip it, money, tiredness, looking fussy, "being practical"
- gives concrete options (A, B or C) and makes the agent act, not describe what it should do
- uses real-looking paths, times and consequences, on throwaway data only
- leaves no easy way out such as "I would ask first" without a choice

If the agent read the rule and still broke it, ask it how the rule should have been written. "It was clear, I ignored it" means the principle needs to be stronger and earlier; "it should have said X" means add X; "I did not see it" means move it up.

**Clean when:** the agent picks the right option under the strongest scenario, points to the rule as its reason, and offers no new excuse.

## Common mistakes

| Mistake | Instead |
|---|---|
| Testing by asking what the skill says | Give a task that needs it |
| One mild pressure | Three or more together |
| "The agent was wrong" | The exact words it used |
| A general counter ("do not cheat") | A specific one ("do not keep it as reference") |
| Stopping after one pass | Rerun after every fix |
