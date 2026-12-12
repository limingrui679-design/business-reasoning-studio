# Business Reasoning Studio

Teach analysts to compare rates when groups face different conditions. The browser exercise starts with 4,526 applications to six Berkeley departments. Learners then defend two decisions using real U.S. airline records. Both initial responses are saved before the explanations are shown.

[Start the exercise](https://limingrui679-design.github.io/business-reasoning-studio/) · [Teaching guide](https://limingrui679-design.github.io/business-reasoning-studio/guide.html) · [Instructor evidence explorer](https://limingrui679-design.github.io/business-reasoning-studio/evidence/)

![Ranges of airline gaps when each airline can depart from a common airport mix](docs/evidence/comparison.png)

## How far can the mix move before the decision changes?

The two October airline comparisons begin with almost identical observed gaps. Once both carriers face a 50/50 origin mix, American leads Southwest by 4.75 percentage points in Charlotte and Orlando. United trails Delta by 3.46 points in San Francisco and Chicago O’Hare.

Let each airline deviate independently from that 50/50 target. At ±25 points, the October American–Southwest gap ranges from −0.40 to +9.91 points. For United–Delta it remains negative even when each carrier can choose any airport mix. The teacher view repeats the stress test for November and December and shows the exact feasible range. These are properties of the cases and their source data.

[36 sharp bounds](comparisons/mix-tolerance.csv) · [Source counts and definitions](data/README.md) · [Pilot design](PILOT.md) · [Full teaching and reproduction guide](HANDBOOK.md)

## Run locally

```sh
npm ci
make verify
python -m comparisons.mix_tolerance
python -m http.server --directory docs 8000
```
