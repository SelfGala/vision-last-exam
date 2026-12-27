# Reviewer notes for sport-gaze-sync-001

This is a single, selected pilot. The submitted start label has whole-second provenance. The independent event label has frame-level provenance. Neither a calibrated eye tracker nor a synchronized screen capture was available.

## Reproduction

From this directory, run the following commands with Python 3.11, NumPy, OpenCV and SciPy. The local run used 3.11.0, 2.4.6, 4.13.0 and 1.17.1 respectively. No network access or additional recordings are needed.

```sh
python test_predictions.py
python recheck.py
python recheck.py --scan
```

The last command recomputes the search on both released videos. It checks the input hashes, remeasures the labeled toss, regrades the blind predictions and grades the media-derived answer. Run `python replay_evidence.py /path/to/assets` separately to inspect what the search reads and the alternatives it considers. This search has no access path in its code to labels, the original edit, eye-frame offsets or the grader. The Harbor oracle in `solution/solve.sh` writes a fixed annotation for deterministic infrastructure testing. The media search is an author-developed demonstration of feasibility. Its heuristics were developed after seeing this case.

## How the two labels were obtained

1. The viewer reported a player reading of 27 seconds at the end of their 539-frame capture. That reading refers to the viewing edit, which is excluded from the task. We registered the edit to the uncut match file using SIFT correspondences, robust similarity fits on eight anchor pairs and grayscale differences in the common view. For each sampled edit frame i, compare source frames i+5 through i+184. The best match for edit frame 810 is match frame 912. Its average absolute pixel error is 0.64 versus 2.93 for the runner-up. All 31 nearby frames in `registration.csv` agree on a +102 frame offset. The edit runs at 30 fps and the released match runs at 30000/1001 fps. Do not apply the frame offset globally. The optional author-side script `register_edits.py` regenerated the same 31 rows from the two original match files.
2. Frame indices start at zero. We preserved the match frame order and retained its first 23376 frames. The time of frame 912 is 30.4304 s. The viewing crop contains frames [308, 473) of the eye capture, whose full duration is 1617301/90000 s. The nominal onset is 30.4304 − (539 − 308) × 1617301 / (90000 × 539) = 22.728967 s. Retiming the crop to 30 fps changes its duration by about 1 ms. The benchmark asks for the 5.5 s interval [start, start + 5.5).
3. A whole-second display can round or truncate. Assuming the reading describes the recording endpoint without a further human delay, the combined range is [−0.5,+1) s plus about 0.04 s for frame registration. This motivated the inclusive 1.10 s start tolerance. The earliest plausible end is about 27.69 s. The preceding toss at frame 643 is already earlier than the earliest plausible start. The last service in this bracket is the one at frame 825. Unrecorded delay at the endpoint remains a limitation. The numeric start is a scoring centre, with no claim of subframe synchronization.
4. The server on the right tosses a white ball before the next stroke. In frames 816–833 measure the upper bright component inside x=[551,692), y=[105,192). For frames 824/825/826 its centre y at threshold 155 is 132.29/131.73/132.17 px. All 17 thresholds from 120 to 200 in steps of 5 choose frame 825. A quadratic fit gives 825.28. Frame 825 is at 27.5275 s. The 0.10 s margin is about three frames and exceeds both the timing resolution and the measured fit discrepancy. See `apex_audit.py` and `ball_measurement.json`.

## Evidence from the two inputs

Stabilize the eyes using both inner corners, then track dark iris and upper-lid regions. In the eye recording, the fastest rightward sweep is at frame 9, the high-right band spans frames 37–67, the subsequent downward excursion is strongest at frame 100 and the upward extremum is at frame 164, the final frame. The last extremum is censored by the crop boundary. It cannot by itself identify a toss.

Search all 23376 match frames for compact moving highlights. Use short approximately ballistic tracks to propose tosses and low rightward bounces. Use fast horizontal tracks for crossings and large frame differences for possible cuts. Treat a glance far to the right as possible tracking of a ball off the table, and allow a nominal 0.3 s to reacquire the action after a cut. The detector generates 121 arc proposals, including false positives, of which 69 are on the right. It also checks 211 low tracks. The detector may miss some services.

The surviving sequence is the rightward crossing at 675.82, the visible low ball near frame 705, the edit at 757, and the next toss around 825. The corresponding times are approximately 22.55, 23.52, 25.26 and 27.53 s. Averaging the crossing and toss offsets gives 22.14794 s. The predicted pair scores 1. Without gaze calibration, variable reaction times leave substantial uncertainty in the onset.

### Sensitivity and counterexample

* Each of four timing widths (0.35, 0.45, 0.55 and 0.65 s) and three floor-support thresholds (7, 8 and 9 of 11 frames) gives this same sole candidate. The support test looks for a compact bright object on a nearly neutral floor.
* Dropping the low-ball requirement at 0.45 s leaves nine candidates. At width 1.5 s and support 8, frame 17024 also survives. Its detected low track precedes the toss by about 2.84 s versus the observed eye-event gap of 4.23 s. The corresponding gap at frame 825 is about 4.00 s.
* These conditions were developed on the recording after inspection. They rely on the viewer tracking the ball for part of the interval. Unrelated glances, missed tracks or different lags could change the answer. The grid tests stability of this interpretation. It cannot establish information-theoretic uniqueness or human difficulty. Reviewer verification is needed.

### Comparing the closest alternatives

Run `python compare_points.py` for the following timing comparison and the endpoint arithmetic. This is a diagnostic with manually reviewed frames, separate from the blind search. Compare at 960 × 432, using frame numbers from zero. For each point put the final ball crossing at eye frame 9, regardless of the predicted start. Convert subsequent match frame f to eye frame 9 + (f − crossing) × 1.001. This comparison uses neither the chosen end of the sustained right glance nor an assumed adjustment for cut delay.

| Toss | Last crossing | Approximate first floor contact | Cut | Contact, cut and toss in eye frames |
| ---: | --- | ---: | ---: | --- |
| 825 | 675.8 right | 700–701 | 757 | 33.7, 90.3, 158.3 |
| 11063 | 10912 right | 10924–10925 | 11017 | 21.5, 114.1, 160.2 |
| 8146 | 7989.6 left | — | 8097 | —, 116.5, 165.6 |
| 17024 | 16912.6 right | ~16935 | 16979 | 31.4, 75.5, 120.5 |

The vertical eye proxy has downward peaks at frames 36 and 100. The upper extreme at 164 is a boundary observation. Identifying a cut with a change in gaze is a hypothesis. The first row places contact near the first downward peak, the edit before the second and the toss during the final rise. In the second row the toss timing fits almost as well. Inspect the right floor near (793, 350) in frames 10924–10925. The ball **does bounce** and exits at the right edge by about 10936. The automated floor test misses it. Its bounce is earlier relative to the sweep and the cut is later than the second downward movement. The third row has the opposite final travel direction. Watch frames 7989–8007 on the left.

The last row illustrates a sensitivity of the search. At width 0.65 s and support 8, changing the rightward marker from 37 to 67 and the cut adjustment from 0.3 to 0 s can select 17024 via the crossing at 16884. Inspect frames 16903 and 16912–16913. There is a return and another rightward passage before the point ends. Using the last passage moves this toss to eye frame 120.5, well before the final upward movement. These comparisons favor 825 if the viewer followed the last ball out and then looked at the server. Neither gaze target nor reaction latency is measured. A viewer looking elsewhere could defeat this inference.

### Endpoint sensitivity

The assumed rounding and truncation models give starts in [22.188967, 23.768967) s with the stated registration allowance. Frame 825 is inside every such interval, with only about 0.161 s between it and the earliest possible end. This is a conditional margin. A further unrecorded advance of the displayed time relative to the actual endpoint can remove it. The match-to-match registration tests the identity of video frames. It does not synchronize the viewer's clock. The predicted 22.14794 s passes the verifier, about 0.58 s before the label centre. It is not used to set the label.

## Blind evaluation protocol

See `baseline.json` for scores and `manifest.json` for input hashes. Each final visual run used a fresh GPT-6.3 Astra xhigh context, the same two videos and the exact task prompt. No previous answer, edit, source identifier, calibration record, label or feedback was supplied. Agents were instructed to work locally in separate directories, without search, APIs or other agents. The runs used local tools with web_search = 0. They do not have a separate network-namespace attestation. A single answer was frozen before grading each time. The text-only control received the prompt alone. A uniformly drawn legal start has acceptance probability bounded above by 2.2 / 774.4792, about 0.284%, even before checking the toss. This calculation assumes uniform guessing. Actual guesses can be biased.

The first visual run tracked eye corners and iris positions. It recognized the rightward saccade and a later down-then-up motion. It paired them with a different point, a cut at frame 11017 and a real toss at 11063. Its local ball-centre measurements were 125.29, 124.49 and 125.49 px. Its submitted pair was legal and the first choice was wrong by several minutes. This point is a genuine near-match, including a bounce missed by the low-track filter as discussed above. The failure concerns temporal association. The same qualitative eye movements admit competing explanations, so ambiguity remains a review question.

A second independent run stabilized the eyes with optical flow, estimated iris displacement and matched the return from a downward glance to a different edit at frame 8097. It measured y = 101.71, 100.51 and 101.28 px around frame 8146. The geometric apex was plausible, but this exact-format prediction again matched the wrong rally. The nearby low tracks had only two supporting frames. Both predictions were within their own 5.5 s intervals and failed both target tolerances.

This window was selected after testing several offsets and durations. In particular a different 6 s crop around the same event was solved by a fresh xhigh session. The trials overlap and do not estimate a population pass rate. A different 9.2 s one-eye task on two rally endings was also solved twice. These outcomes concern different inputs and prompts. A blinded human slow-motion trial and independent review of the gaze-to-event assumption are pending.

## Data handling

The full match supplied by the contributor lasts about 13 min 34 s. The task retains the play in original order, removes the closing sequence, masks the upper corner graphics and crops away the score strip. The supplied viewing edit is used only for calibration. The eye recording was processed frame by frame using tracked corneal highlight regions and interpolation from their surrounding pixels. This softens some iris detail. No readable screen image was found in the reviewed processed crop. The crop still contains identifying eye features. Only the processed eye recording is cleared by the contributor for release. See `../NOTICE` for separate rights and attribution.
