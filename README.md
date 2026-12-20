# Business Reasoning Studio

**[Live Demo · Learn](https://business-reasoning.limingrui2.chatgpt.site/#lesson)**  ·  [Source](product/public/)  ·  [Architecture & walkthrough](product/README.md)  ·  [Test runs](https://github.com/limingrui679-design/business-reasoning-studio/actions/workflows/product.yml)

Make a prediction from headline rates, work through a counterexample and revise the comparison on two airline cases.

<details>
<summary>Preview on desktop and mobile</summary>

[![Business Reasoning Studio · Learn on desktop](product/screens/desktop.png)](https://business-reasoning.limingrui2.chatgpt.site/#lesson)

[Mobile view](product/screens/mobile.png) · [Reproduce these results](product/README.md#verification)

</details>

Teach analysts to compare rates when groups face different conditions. The browser exercise starts with 4,526 applications to six Berkeley departments. Learners then defend two decisions using real U.S. airline records. Both initial responses are saved before the explanations are shown.

[Start the exercise](https://limingrui679-design.github.io/business-reasoning-studio/) · [Teaching guide](https://limingrui679-design.github.io/business-reasoning-studio/guide.html) · [Instructor evidence explorer](https://limingrui679-design.github.io/business-reasoning-studio/evidence/)

![Ranges of airline gaps when each airline can depart from a common airport mix](docs/evidence/comparison.png)

**[Explore the companion classroom study](https://business-reasoning.limingrui2.chatgpt.site/?view=campus&site=11&design=0&subset=0#campus)** · [Replication](product/decisions/README.md)

A separate analysis of ManyClasses 1 lets instructors compare predictions for one, two or three campuses. Try the same question with campus 11 in the test group.

## How far can the mix move before the decision changes?

The two October airline comparisons begin with almost identical observed gaps. Once both carriers face a 50/50 origin mix, American leads Southwest by 4.75 percentage points in Charlotte and Orlando. United trails Delta by 3.46 points in San Francisco and Chicago O’Hare.

Let each airline deviate independently from that 50/50 target. At ±25 points, the October American–Southwest gap ranges from −0.40 to +9.91 points. For United–Delta it remains negative even when each carrier can choose any airport mix. The teacher view repeats the stress test for November and December and shows the exact feasible range. These are properties of the cases and their source data.

[36 sharp bounds](comparisons/mix-tolerance.csv) · [Source counts and definitions](data/README.md) · [Pilot design](PILOT.md) · [Full teaching and reproduction guide](HANDBOOK.md)

## How many flight outcomes would change the ranking?

In October the equal-origin AA–WN gap was +4.7515 points across 15,931 eligible flights. Changing 29 WN outcomes at Charlotte from late to on time would erase it. The UA–DL comparison required 76 changes. In January 2025 the same UA–DL comparison reversed direction. Across 12,359 eligible flights, its new +1.24-point lead could be erased by 16 outcome changes. [January source cells](comparisons/january-cells.csv). [Inspect the comparison](https://limingrui679-design.github.io/business-reasoning-studio/evidence/#decision-audit) · [Reproduce](comparisons/outcome_fragility.py)

## Run locally

```sh
npm ci
make verify
python -m comparisons.mix_tolerance
python -m http.server --directory docs 8000
```
