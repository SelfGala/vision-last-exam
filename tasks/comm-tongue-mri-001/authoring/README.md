# Tongue MRI and speech pairing

## Source and independent labels

The source is [USC-TIMIT](https://doi.org/10.5281/zenodo.19422914), MRI session F1. The three input containers have synchronized microphone and MRI streams. We selected non-overlapping speech windows before the blind run, used the same start time for both modalities and independently permuted the two file sets. The true assignment follows solely from the source container and time. See `windows.json` for the source hashes, frame numbers, sample offsets and assigned file IDs. Frame and sample indices are zero-based.

For each record take 16 MRI frames beginning at the indicated frame. Keep rows 19 through 50 and columns 23 through 50 inclusive in the native 68 by 68 grayscale data and encode as FFV1. Decode the audio from the start of the source with FFmpeg into mono signed 16-bit PCM at 16 kHz. Start at round(frame_index × 16000 / 23.18) and retain 11,044 samples. All clips have equal lengths within each modality. This preserves the source's time base, including any residual alignment error in the corpus. Metadata and identifying exterior views have been removed. No neural image or speech synthesis was used.

## How to check the evidence

The visible air gap varies as the tongue approaches the roof of the mouth. Both its shape and the changing constrictions correspond to structure in the microphone spectrum, but speech phase and tiny movement differences make single frames unreliable. A cross-clip check avoids having to recognize complete words.

Run `python authoring/check.py` from the task directory with NumPy, SciPy and OpenCV. Only the two media lists enter the solver. At each video time it measures pixel shape and the corresponding time step in each candidate audio clip using 32 logarithmically spaced bands. It partially whitens both representations, compares every pair of short temporal neighbourhoods within each modality, then compares the resulting 16 by 16 similarity blocks across modalities.

For a permutation p the objective is the sum of 36 normalized block inner products, one per unordered pair of video IDs i,j paired with audio IDs p(i),p(j). The score is not a probability. Exhaustive search over all 362,880 permutations gives 9.90443 for the source assignment and 9.41901 for the closest alternative. The source assignment remains first with each of the five prescribed changes to spectral normalization, band count, spatial smoothing, regularization or temporal context in `check.py`. The smallest gap in that sensitivity check is about 0.023. This establishes separation for this released sample and objective. It does not establish a universal inverse of speech from images.

The exact random bijection chance is 1/362,880. An ordinal pairing based on filenames alone scores 0. No external vocabulary or anatomical model is necessary. The roughly 690 ms window, 28 by 32 internal field and absence of known matches make this a demanding perceptual match even under frame stepping. No timed human study was run.

## One offline blind trial on the final inputs

- Model was GPT-6.3 Astra with reasoning effort xhigh, fresh context, 2026-12-27 UTC. Input file hashes including the question are in `inputs.json`.
- The agent was instructed to use only the released public folder and local computation, without prior answers, other tasks, network, web or other agents. It reported 0 web searches and 0 network calls. This Windows session did not have a separately instrumented network namespace.
- The agent compared acoustic spectra and audible consonants to the positions of the tongue and soft palate. Its frozen response in `blind.json` is a valid bijection. The verifier gives 0 for two swapped sounds, with seven links correct. The incorrect assignment has objective 6.83888. Its method missed a cross-clip distinction between short gestures. The response passed the format checks.
- A separate pilot with longer clips and paired calibration examples was solved. That pilot is not counted as a failure. No missed label was used to modify the challenge after the blind trial.
