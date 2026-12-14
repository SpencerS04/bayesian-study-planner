# Bayesian Study Planner: Final Report

**COSC 329 Final Project**
**Spencer Stephen**

**Repo:** https://github.com/SpencerS04/bayesian-study-planner

## 1. Introduction

For this project I built a study planner that decides what a student should do today to get ready for an exam, and then puts that plan on their Google Calendar. Each day it picks one of three actions:

1. **Intense**: a mandatory 5 hour study block
2. **Light**: a 1 hour light review session
3. **Rest**: clear the calendar and take a rest day

The planner uses a Bayesian network to model how hard the student finds three course concepts, how stressed they are, and how many days are left before the exam. It queries the network for the chance of passing the exam and the chance of being stressed for each action, then uses a utility function to work out the expected utility (EU) of each action. It picks the action with the highest EU and adds it to the calendar.

The goal was to show the planner actually adapts to the student. A struggling student should get pushed to study more, and an advanced student who's already prepared shouldn't be made to cram for no reason. To show this I simulated three students (struggling, average, advanced) and compared what the planner tells each of them to do.

Everything is written in Python. I used **pgmpy** for the Bayes net and inference, the **Google Calendar API** for the calendar, and pandas/matplotlib for the results. There's no machine learning training in this project, all the probabilities are handcrafted by me (more on this in section 3 and the discussion).

## 2. The Bayesian Network

The network has 10 variables. I wanted to keep it small enough that I could write out and explain every CPT by hand.

| #   | Variable                 | States                           | Role      | Meaning                                    |
| --- | ------------------------ | -------------------------------- | --------- | ------------------------------------------ |
| 1   | ProbabilityDifficulty    | easy, hard                       | evidence  | how hard the student finds probability     |
| 2   | BayesNetsDifficulty      | easy, hard                       | evidence  | how hard the student finds Bayes nets      |
| 3   | DecisionTheoryDifficulty | easy, hard                       | evidence  | how hard the student finds decision theory |
| 4   | Mastery                  | low, medium, high                | hidden    | overall mastery of the exam material       |
| 5   | CurrentStress            | low, high                        | evidence  | how stressed the student is today          |
| 6   | DaysRemaining            | few (1-3), some (4-7), many (8+) | evidence  | days until the exam                        |
| 7   | StudyAction              | intense, light, rest             | decision  | today's action                             |
| 8   | Preparedness             | low, high                        | hidden    | how prepared they'll be on exam day        |
| 9   | Stress                   | low, medium, high                | **query** | stress going into the exam                 |
| 10  | ExamSuccess              | fail, pass                       | **query** | whether they pass                          |

![Network diagram](network_diagram.png)

The way I thought about the edges:

- The three **concept difficulties feed into Mastery**. The more concepts are hard, the lower the mastery. I put Mastery in the middle so the later CPTs don't blow up in size. If Preparedness had all three concepts as parents directly its CPT would have way too many rows to handcraft.
- **Mastery, StudyAction and DaysRemaining feed into Preparedness.** You start from what you already know, then today's action moves it up or down. The action matters more when the exam is close because there's less time to make up for a rest day.
- **CurrentStress, StudyAction and DaysRemaining feed into Stress.** Stress builds on how stressed you already are. Intense study raises it, rest lowers it, and an intense block with only a few days left is basically last minute cramming which is the thing the planner should try to avoid.
- **Preparedness and Stress feed into ExamSuccess.** Being prepared is the main thing, but high stress still hurts you even if you're prepared.

StudyAction is a decision node but I put it in the network as a root node with a uniform prior so pgmpy can treat the whole thing as a normal Bayes net. To try an action I just set it as evidence. Since it has no parents, conditioning on it is the same as actually choosing it, so P(outcome | evidence, StudyAction = a) is what happens if we take action a.

More details: [docs/model_design.md](model_design.md).

## 3. The CPTs

All the CPTs are handcrafted, there was no data to learn them from. Every number is explained in [docs/cpt_explanations.md](cpt_explanations.md), here's a summary of the main ideas.

**Priors.** Probability is the topic most students already know so it's 70% easy. Bayes nets is the newest topic so it's 50/50. Decision theory is 60% easy. CurrentStress is 60% low. DaysRemaining and StudyAction are uniform because they are always given as evidence so their priors don't matter.

**Mastery.** All easy gives 75% high mastery and all hard gives 80% low mastery. With one or two hard concepts it's somewhere in between. A hard probability concept hurts a bit more than the others because it's the foundation for the other two topics.

**Preparedness.** This is the most important table because it decides how much studying actually helps. Some example rows for P(Preparedness = high):

| Mastery | Action  | few days | some days | many days |
| ------- | ------- | -------- | --------- | --------- |
| low     | intense | 0.55     | 0.58      | 0.60      |
| low     | rest    | 0.08     | 0.25      | 0.42      |
| high    | intense | 0.93     | 0.94      | 0.95      |
| high    | rest    | 0.86     | 0.89      | 0.92      |

The key idea is **diminishing returns**. For a low mastery student, intense vs rest is a huge difference (0.55 vs 0.08 with few days left). For a high mastery student it barely matters (0.93 vs 0.86) because they already know the stuff.

**Stress.** Intense study with few days left and high current stress gives 70% high stress. Rest with many days left and low current stress gives only 4%. Stress does not depend on the concept difficulties in my network, just on current stress, the action and days left.

**ExamSuccess.** If prepared and low stress, 95% pass. If prepared but high stress, 78% pass. If not prepared, only 15-30% pass.

**Tuning.** I didn't get these right the first time. In my first version intense study never won for anyone because the preparedness boost from it was too small compared to the stress it caused. I raised the intense rows for low and medium mastery and made ExamSuccess depend more on preparedness. Later, when doing the scenarios, the advanced student who was stressed with 1-3 days left was still told to do a light review because rest dropped their preparedness too much (0.90 to 0.82). That didn't really make sense for someone who already knows the material, so I raised the high mastery rest row from (0.82, 0.88, 0.92) to (0.86, 0.89, 0.92). After that the three students got three different actions in the same situation.

## 4. Inference Task

For each action a the planner computes:

```
P(ExamSuccess, Stress | ProbabilityDifficulty, BayesNetsDifficulty,
                        DecisionTheoryDifficulty, CurrentStress,
                        DaysRemaining, StudyAction = a)
```

- **Query variables:** ExamSuccess and Stress (as a joint distribution)
- **Evidence:** the 3 concept difficulties, CurrentStress, DaysRemaining
- **Decision (set as evidence):** StudyAction
- **Hidden (summed out):** Mastery, Preparedness

I query ExamSuccess and Stress because those are exactly what the utility function needs (exam success vs stress). I query them **jointly** instead of separately because they aren't independent. Stress is a parent of ExamSuccess, and they both depend on the action and days left, so just multiplying the two marginals together would give wrong numbers.

The algorithm is pgmpy's built in **Variable Elimination**. The network is small (10 variables, at most 3 states each) so exact inference is basically instant and there's no need for sampling. One of my tests checks that VE gives the same answer as brute force summing over the whole joint distribution.

If some evidence is missing (like the student doesn't know how hard decision theory is yet), you can just leave it out and pgmpy uses the prior.

More details: [docs/inference_task.md](inference_task.md).

## 5. Actions and Utility Function

The three actions and what they put on the calendar:

| Action  | Calendar event                                                        |
| ------- | --------------------------------------------------------------------- |
| intense | 5 hour "Intense study block" from 9:00 to 14:00                       |
| light   | 1 hour "Light review" from 19:00 to 20:00                             |
| rest    | clears that day's planner events and adds an all day "Rest day" event |

The utility function depends on the two query variables:

```
U(ExamSuccess, Stress) = 100 * [ExamSuccess = pass] - λ * cost(Stress)

cost(low) = 0, cost(medium) = 10, cost(high) = 30
```

With the default λ = 1 this gives:

|      | low stress | medium stress | high stress |
| ---- | ---------- | ------------- | ----------- |
| pass | 100        | 90            | 70          |
| fail | 0          | -10           | -30         |

Passing is worth 100 because it's the main goal. Medium stress is a small penalty since some exam stress is normal. High stress is 3 times worse than medium because high stress from cramming is the thing the planner is supposed to stop. Passing while really stressed (70) is still way better than failing though. λ is the stress weight, so a student who cares more about their mental health than their grade can turn it up with `--stress-weight`.

Expected utility for each action:

```
EU(a) = sum over e, s of P(ExamSuccess = e, Stress = s | evidence, StudyAction = a) * U(e, s)
```

The planner takes the action with the highest EU. If there's a tie it picks the less demanding one (rest, then light, then intense) so it never adds stress for no reason.

More details: [docs/decision.md](decision.md).

## 6. Calendar Integration and Full Pipeline

`src/main.py` runs the whole thing from the command line: build evidence from the flags -> run inference for each action -> compute EU -> pick the best action -> put it on the calendar. For example:

```bash
python -m src.main --days 2 --student struggling --stress high
```

The calendar code (`src/calendar_api.py`) tags every event it makes with a private property, so when it clears a day for a rest day or replaces an old plan it only ever deletes its own events and never the student's personal ones. Running it again on the same day replaces the old plan instead of stacking events. The calendar ID is kept in a `.env` file and the Google credentials are not committed to the repo. Adding `--dry-run` shows the decision without touching the calendar.

I demoed the calendar changing between the three students in the presentation video.

## 7. Testing

There's no trained model, so there's no accuracy to report. My testing criteria is that **every unit test passes**, and that the scenario results show different students getting different actions. I used pytest and there are **110 tests and they all pass**.

| Test file            | What it checks                                                                                                                                                       |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| test_model.py        | 10 variables, every CPT row sums to 1, the CPTs go in the right direction (more hard concepts = lower mastery, more study = more preparedness and more stress)       |
| test_inference.py    | VE matches brute force enumeration, the joint sums to 1, marginals agree with the joint, bad evidence/actions are rejected                                           |
| test_decision.py     | utility table values, EU is the probability weighted sum, the best action has the highest EU, ties go to the easier action, different students get different actions |
| test_calendar_api.py | events have the right times and lengths, rest is an all day event, only planner events get deleted, helpful errors when setup is missing                             |
| test_main.py         | command line flags, dry run doesn't touch the calendar, re-running a day replaces the plan                                                                           |
| test_scenarios.py    | the three students only differ in concept difficulty, they get three different actions, countdown plans every day                                                    |
| test_diagram.py      | the network diagram gets drawn                                                                                                                                       |
| test_sensitivity.py  | noisy CPTs are still valid, as λ goes up the action only goes intense -> light -> rest                                                                               |

The calendar tests use a fake calendar (`tests/fakes.py`) so they run without internet or a Google account. I tested the real Google Calendar by hand with `scripts/calendar_smoke_test.py` and the demo commands above.

**Data:** there's no external dataset. The inputs are the simulated students in `src/scenarios.py`. All of the generated tables and charts are in the [`results/`](../results) folder and can be remade with `python -m src.results` and `python -m scripts.sensitivity`.

## 8. Results

### 8.1 The simulated students

| Student    | Probability | Bayes nets | Decision theory |
| ---------- | ----------- | ---------- | --------------- |
| Struggling | hard        | hard       | hard            |
| Average    | easy        | hard       | easy            |
| Advanced   | easy        | easy       | easy            |

### 8.2 Same situation, different students

All three students are put in the same situation: high current stress and the exam in 2 days. The only difference is concept difficulty.

![Comparison](../results/student_comparison.png)

| Student    | Action      | EU intense | EU light | EU rest  | P(pass) of chosen action |
| ---------- | ----------- | ---------- | -------- | -------- | ------------------------ |
| Struggling | **intense** | **32.9**   | 26.6     | 21.6     | 0.57                     |
| Average    | **light**   | 45.0       | **46.6** | 42.6     | 0.63                     |
| Advanced   | **rest**    | 50.7       | 57.3     | **58.4** | 0.70                     |

Each student gets a different action even though the only thing that changed is how hard they find the concepts. For the struggling student, intense raises P(pass) from 0.34 (rest) to 0.57, which is worth the extra stress. For the advanced student intense only raises P(pass) from 0.70 to 0.74 but P(high stress) goes from 0.25 to 0.70, so resting is better.

### 8.3 Decisions in every situation

Each student with low or high current stress and with 2, 5 or 10 days left:

![Decision grid](../results/decision_grid.png)

- Intense only happens for the struggling student with 1-3 days left.
- Light review is the most common choice.
- High current stress pushes things toward rest. With 8+ days left every stressed student rests, and the stressed advanced student rests even with 1-3 days left.

### 8.4 Two week countdown

I also ran the planner every day for the 14 days before the exam. Each day it's re-run with one less day, and today's stress depends on yesterday's action (intense -> high, rest -> low, light -> stays the same). Everyone starts with high stress.

![Countdown](../results/countdown.png)

Everyone starts with a rest day since they're stressed and have lots of time. After that their stress is low so they do light reviews. The struggling student switches to intense for the last 3 days. The average and advanced students never cram at all.

### 8.5 Sensitivity analysis

To see how much the results depend on my handcrafted numbers I ran two extra experiments in `scripts/sensitivity.py`.

**Changing the stress weight λ.** For the same situation as 8.2 (high stress, 2 days left), I tried λ from 0 to 4 and recorded where each student's action changes:

![Lambda sweep](../results/sensitivity_lambda.png)

| Student    | intense when λ < | light when λ in | rest when λ ≥ |
| ---------- | ---------------- | --------------- | ------------- |
| Struggling | 1.90             | 1.90 - 2.15     | 2.15          |
| Average    | 0.80             | 0.80 - 1.90     | 1.90          |
| Advanced   | 0.10             | 0.10 - 0.80     | 0.80          |

**Adding noise to the CPTs.** I added random noise of ±0.02, ±0.05 and ±0.10 to every conditional CPT entry (then renormalized), 50 times for each level, and counted how many of the 18 decisions in the decision grid changed.

| Noise | avg decisions changed (of 18) | max changed | trials where the 3 students still got 3 different actions |
| ----- | ----------------------------- | ----------- | --------------------------------------------------------- |
| ±0.02 | 1.6                           | 4           | 78%                                                       |
| ±0.05 | 3.8                           | 8           | 48%                                                       |
| ±0.10 | 6.3                           | 11          | 16%                                                       |

The decisions that flipped most often were advanced/low stress/many days (light vs rest), struggling/low stress/some days (intense vs light) and average/high stress/some days (light vs rest). Raw numbers are in `results/sensitivity_lambda.csv` and `results/sensitivity_noise.csv`.

## 9. Discussion

### Were the results expected?

Mostly yes, since I was going for the big picture. The struggling student gets pushed to study hard close to the exam, the average student gets steady light reviews, and the advanced student is allowed to rest. This happens because of the diminishing returns in the Preparedness CPT. For a low mastery student one extra day of intense study moves P(prepared) a lot, but for a high mastery student it barely moves it, while the stress cost is the same for everyone. So the expected utility calculation naturally gives different answers for different students, which is the point of using decision theory instead of just a fixed rule.

The λ sweep also came out the way I expected. As stress counts more, every student moves from intense to light to rest and never goes back, and the struggling student needs the biggest λ before they're told to rest (2.15 vs 1.90 vs 0.80). This makes sense since they have the most to lose by not studying.

### What was unusual or surprising

- It wasn't as "automatic" as I expected. In my first version of the CPTs, intense study never won for anybody. I had to go back and make studying matter more for preparedness. Then I had to change the advanced student's rest row again to get three different actions. So the "adapting" behaviour partly comes from me tuning the numbers.

- The decisions weren't super stable, which the noise experiment shows. With only +-0.02 noise (which is smaller than how precise any of my guesses actually are) about 1-2 decisions out of 18 change on average and in 22% of trials the three students don't get three different actions anymore. With +-0.10 that drops to only 16% of trials. The cases that flip are the ones with really close EUs in the decision grid, like advanced/low/many where light and rest are 81.5 vs 81.0. Also the default λ = 1 is only 0.2 away from the advanced student's switch point of 0.8, so the "advanced student rests" result depends quite a bit on the exact stress weight. When two actions are this close the choice doesn't really matter much in terms of EU, but it does mean the planner won't perfectly pick between them.

- The struggling student still isn't likely to pass, since even with an intense block their P(pass) is only 0.57. This is because the model treats today's action as if it decides all of the exam day preparedness. In real life doing intense study three days in a row should add up, but in my model, day 2 of intense study is no better than day 1. The countdown simulation re-runs the planner each day but the network has no memory of what happened yesterday except through the stress rule I wrote by hand. Because of this the EU each day actually goes down as the exam gets closer (60.4 at 13 days -> 32.9 at 1 day for the struggling student) even though they've been studying the whole time.

- Stress doesn't depend on how hard the material is. P(high stress) is exactly the same for all three students for the same action. In reality a struggling student is probably more stressed than an advanced one before the same exam. This was a choice I made to keep the CPTs small, but it probably makes the planner a bit too willing to give the struggling student intense blocks.

### How the results could be improved

- Learn the CPTs from data. The biggest weakness is that the numbers are made up. If I had data on students (quiz scores, study hours, stress surveys, exam results) I could learn the CPTs with maximum likelihood or Bayesian estimation with Dirichlet priors (pgmpy has both). The handcrafted values could be used as the prior and then updated as data comes in, which would also reduce the fragility the sensitivity analysis showed.
- Plan more than one day at a time. Right now it's a greedy one day decision. A better approach would be a dynamic Bayesian network where Mastery and Stress carry over from day to day, and then solve it as a Markov decision process (e.g. with value iteration) so the planner can plan the whole two weeks. Then studying early would actually build up preparedness, and it could plan things like "light reviews now so you don't need to cram later".
- Add an edge from Mastery to Stress. That way struggling students would be modelled as more stressed, which is more realistic.
- More and more specific actions. For example a medium 2-3 hour session, or studying a specific concept (just Bayes nets). Studying the hardest concept should help more than studying one you already know.
- Change the utility function. Right now passing is all or nothing. Using the actual grade (or more ExamSuccess states like fail / pass / A) would reward advanced students for still studying a bit. It could also be made risk averse, or the stress cost could be counted per day instead of only once before the exam.
- The planner could decide if it's worth giving the student a short quiz first to find out how hard a concept is before choosing an action, using value of information from the course.
- When two actions are within a couple of EU points the planner could say it's a close call, or show the user both options, instead of acting like one is clearly better.
