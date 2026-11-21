# X-factor and power hitting in cricket batting: research notes for a phone-video coaching app

Compiled 2026-11-21. Sources were read directly where marked. Verification tags used throughout:

- **[FT]** read in full text (PDF or HTML)
- **[ABS]** read the abstract only (PubMed or the publisher record)
- **[SEC]** known only from a secondary source or a search-engine summary; not read directly
- **[UNVERIFIED]** could not be confirmed. Treat it as a lead, not a fact.

Numbers are copied as printed and are mean ± SD unless stated. "DS" means the start of the downswing, which these papers treat as the top of the backlift. "IMP" means bat–ball impact, and "SE" means stride end (front foot flat).

---

## 1. The two papers the user was given, and the rest of the Loughborough power-hitting programme

### 1.0 Both links are the same paper

- `sciencedirect.com/.../pii/S0167945718303026` is the **published version**. ScienceDirect returned 403 to automated fetches, so I confirmed the metadata through Crossref and the PubMed abstract (PMID 30500770).
- `stuartmcnaylor.com/publication/CB3tech/Peploe_et_al_2019.pdf` is the **accepted manuscript** of that same article. Its cover page carries DOI 10.1016/j.humov.2018.11.004 and the Loughborough repository record hdl.handle.net/2134/36594, licensed CC BY-NC-ND 4.0.

**Citation:** Peploe, C., McErlain-Naylor, S. A., Harland, A. R., & King, M. A. (2019). *Relationships between technique and bat speed, post-impact ball speed, and carry distance during a range hitting task in cricket.* **Human Movement Science, 63, 34–44.** It was published online on 27 Nov 2018. Affiliations are Loughborough University and the University of Suffolk. It was part-funded by the ECB.

The published abstract (PubMed) is identical in substance to the accepted manuscript abstract. The page numbers below refer to the accepted manuscript PDF.

### 1.1 Peploe et al. (2019), Human Movement Science [FT, accepted manuscript]

**Participants (p.4).** There were 20 male batters: age 22.5 ± 3.1 y, height 1.82 ± 0.04 m, mass 80.0 ± 7.8 kg. The group included 3 internationals (England / England Lions), 9 county players (6 of them former England U19), 5 premiership club players and 3 club players. The sample was deliberately heterogeneous.

**Task (p.5).** Each batter played 14 ± 4 shots against a BOLA Professional bowling machine set to a 32.3 m/s release speed and a full length. Inbound ball speed after the bounce was 25.0 ± 1.3 m/s. Batters were told to hit for **maximum carry distance straight back over the machine, "in the same manner that they would attempt in a match"**. They used their own bats, mean mass 1.11 ± 0.07 kg. Only shots projected forwards were kept: n = 239, or 12 ± 2 per batter.

**Capture (p.3–5).** An 18-camera Vicon system ran at 250 Hz. Batters wore 46 body markers, the bat carried 5 markers, and the ball carried 5 retro-reflective tape patches. Data were filtered with a 15 Hz low-pass Butterworth filter and modelled as 14 segments in Visual3D. Hip joint centres came from the ASIS/PSIS markers (Bell et al., 1989). The thorax was defined from markers on the superior and inferior sternum, L1, T10 and C7 (Worthington et al., 2013). **Pelvis and thorax rotations were calculated relative to the global coordinate system using a z-y-x Cardan sequence (Baker, 2001), "to minimise errors as a result of pelvic tilt or lateral rotation"**. Joint angles used an x-y-z Cardan sequence.

**X-factor definition (Table 1, p.7; Fig. 3, p.6).**
- *X-factor DS*: the angular separation between the pelvis and thorax segments in the **transverse plane** at the start of the downswing. In practice this is the difference between the two segments' rotations about the global vertical axis.
- *Max X-factor (DS→IMP)*: the largest X-factor during the downswing.
- *X-factor stretch*: the change in X-factor from DS to that maximum.
- *X-factor reduction (max→IMP)*: the change from the maximum to impact.
- *X′-factor*: the same separation measured in the **frontal** plane.

**Sign convention.** The text says a larger X-factor means "the pelvis rotated more front on towards the bowler" than the thorax (p.13). In other words the hips are open relative to the shoulders. The zero reference of the individual segment angles is shown only in Fig. 3, which did not survive text extraction, so I could not confirm it from the text.

**Event definitions (p.5–6).**
- **DS** is the frame where the bat's angular velocity about the global medio-lateral axis changes from backward to forward rotation before impact. It is a bat-based event, not a hand-based one.
- **SS** (stride start) is when the lead foot's anterior–posterior velocity rises above 0.1 m/s.
- **SE** (stride end) is when the lead foot's linear velocity falls below 0.1 m/s and its angular velocity below 0.1 °/s. This marks the foot flat on the ground, not first contact.
- **IMP** is detected from the change in ball direction.

**Other variables (Table 1).** The paper also measured bat angle at DS and IMP, bat rotation, bat COM height at DS, wrist cocking and uncocking, lead and rear elbow angles and extension, pelvis and thorax angles at IMP, COM anterior–posterior displacement, lead knee angle at IMP, lead knee extension from SE to IMP, and base length (absolute and as a percentage of height).

**Statistics (p.8).** All 239 trials were used for the ball-speed models. For the bat-speed models, each batter was represented by the mean of their 3 fastest-launch trials (n = 20). The method was forward stepwise regression with at most 4 predictors, and results are reported as Wherry-adjusted R².

**Results.**

*Outcome values (p.9, Tables 2–3)*

| Measure | All trials (n = 239) | Central impacts (within 2 cm of the midline) |
|---|---|---|
| Carry distance | 52.1 ± 19.6 m (range 3.5–101.5) | — |
| Vertical launch angle | 37.5 ± 20.4° | 28.3 ± 14.5° |
| Ball launch speed | 28.1 ± 4.1 m/s | 32.3 ± 2.5 m/s |
| Max bat speed | 27.0 ± 2.3 m/s | 27.5 ± 2.0 m/s |
| Bat speed at impact | 26.8 ± 2.3 m/s | 27.3 ± 2.0 m/s |

The kinematic-analysis trials (n = 60) carried 64.2 ± 19.7 m.

*Best-three trials by playing standard*

| Standard | Carry | Launch speed |
|---|---|---|
| International | 72.3 ± 15.8 m | 34.5 ± 1.7 m/s |
| County / England U19 | 68.8 ± 12.5 m | 32.6 ± 1.4 m/s |
| Premiership club | 57.6 ± 24.9 m | 31.6 ± 1.8 m/s |
| Club | 53.6 ± 15.5 m | 30.0 ± 1.6 m/s |

The flight model gave an optimum launch angle of 42°.

*Ball launch speed (Table 4, p.10).*
- Model 1: medio-lateral impact location alone explained 30.1% (SEE 3.45 m/s).
- Model 3: medio-lateral location (coefficient −109.693), bat speed at impact (0.772) and longitudinal location (−35.584) together explained **67.6%** (SEE 2.35 m/s).
- Impact location alone accounted for 43.1% combined.
- Bat mass was **not** correlated with ball speed (r = 0.051, P = 0.446).

*Launch angle (Table 5, p.10; central impacts, n = 99).* Bat angle about the medio-lateral axis at impact explained 82.6% (SEE 6.5°, coefficient 0.954). The discussion text says 82.5%.

*Maximum bat speed (Table 6, p.11; n = 20 batters).*

| Model | Predictors | R² (adjusted) | SEE |
|---|---|---|---|
| 1 | X-factor DS (coefficient 0.147 m/s per °, 95% CI 0.04–0.25) | **28.0%** | 1.65 m/s |
| 2 | + lead elbow extension | 58.6% | — |
| 3 | X-factor DS 0.147 (0.09–0.21), lead elbow extension 0.098 (0.06–0.14), wrist uncocking 0.087 (0.04–0.13), constant 17.920 | **77.7%** | 0.92 m/s |

**No lower-body variable entered the bat-speed model.** That covers lead knee angle, knee extension, base length and COM displacement (p.14).

**Reported X-factor values.** The paper gives a mean maximum X-factor of **25 ± 6°** (p.13). It compares this with baseball hitting at 19 ± 8° (Fleisig et al., 2013), the tennis forehand at 23 ± 8° (Landlinger) and 30 ± 7° (Seeley), and golf at 62 ± 8° (Myers) and 60 ± 7° (Zheng). Cricket separation is much smaller than in golf. The authors suggest this is because batters must react to an unpredictable ball.

**Timing of maximum X-factor.** No time in ms is reported. The maximum is defined inside the DS→IMP window, and the positive "stretch" shows it comes **after** the top of the backlift. The 2021 paper below reports the size of the stretch.

**Interpretation in the paper (p.13–14).**
- It offers a stretch-shortening-cycle rationale.
- It reads the three predictors as a proximal-to-distal order of importance: X-factor first, then elbow, then wrist.
- It recommends that training increase pelvis–upper-thorax separation at DS. It cites Lephart et al. (2007), where an 8-week golf programme produced non-significant X-factor gains.
- Its stated limitations are the small sample, batters using their own bats, ball spin not being measured, and the heterogeneous ability range.

**Errata in the accepted manuscript (worth knowing if you quote it).**
- The captions of Tables 5 and 6 both say "predicting ball launch speed". They actually predict launch angle and maximum bat speed.
- The launch angle–speed correlation is described as a "weak negative correlation" but printed as r = 0.249.
- I have not checked whether the published version corrects these.

### 1.2 Peploe et al. (2017), ISBS conference paper [FT]

**Citation:** Peploe, C., McErlain-Naylor, S., Harland, A., & King, M. (2017). *Relationships between hitting technique and ball carry distance in cricket.* 35th ISBS Conference, Cologne, 14–18 June 2017, pp. 1044–1047.

This is the same cohort and task as §1.1, reported earlier and analysed slightly differently. The standards are listed as 1 England, 2 England Lions, 9 county (6 ex-U19) and 8 club batters.

- **Launch parameters (Table 1):**

| Measure | Range | Mean ± SD |
|---|---|---|
| Launch angle | 0.6–89.5° | 37.5 ± 20.4° |
| Ball launch speed | 17.8–39.5 m/s | 28.1 ± 4.2 m/s |
| Max distal bat-endpoint speed | 17.2–30.9 m/s | 25.7 ± 1.96 m/s |

  Carry was 3.5–103.5 m (52.2 ± 19.6 m). These differ slightly from the 2019 journal values.
- **Ball speed (Table 2):** impact location plus bat speed explained **69.6%** (SEE 2.295 m/s). Impact location alone explained 44.4%.
- **Bat speed (Table 3):** here the best single predictor was **maximum X-factor during the downswing**, which explained **38.4%** on its own (coefficient 0.156 m/s per °, 95% CI 0.065–0.248). Adding front-elbow extension raised this to 51.6%, and adding wrist uncocking raised it to **66.1%** (SEE 0.961 m/s). The model-3 coefficients were 0.134, 0.062 and 0.069, with a constant of 17.622.
- **Difference from the 2019 paper.** The 2017 paper names *max* X-factor as the top predictor. The 2019 paper names *X-factor at DS* (28.0%), and its final model explains 77.7% rather than 66.1%. The 2019 paper used stricter rules for rejecting models: confidence intervals containing zero, multicollinearity, and "fundamentally related" parameters. My **inference**, not the authors' statement, is that this explains the change. Either way, both papers put a pelvis–thorax separation variable first, ahead of lead-elbow extension and wrist uncocking.

### 1.3 McErlain-Naylor et al. (2021), male vs female power hitting [FT, open access]

**Citation:** McErlain-Naylor, S. A., Peploe, C., Grimley, J., Deshpande, Y., Felton, P. J., & King, M. A. (2021). *Comparing power hitting kinematics between skilled male and female cricket batters.* **Journal of Sports Sciences, 39(21), 2393–2400.** doi:10.1080/02640414.2021.1934289.

- **Participants.** 15 male batters (21 ± 3 y, 1.83 ± 0.05 m, 80.4 ± 9.3 kg) and 15 female batters (20 ± 3 y, 1.71 ± 0.05 m, 68.6 ± 7.4 kg). They ranged from university to international level: the men were 5 university, 7 county and 3 international; the women were 5 university and 10 international. Ten of the men also appeared in Peploe et al. (2019).
- **Task.** BOLA machine release was 32.4 m/s for men and 25.7 m/s for women. Incoming ball speed was 25.2 ± 1.2 and 20.1 ± 2.1 m/s. Batters hit straight for maximum carry. The **single best-carry trial** per batter was analysed.
- **Methods.** Same Vicon setup and **same definitions as Peploe 2019**, with pelvis and thorax rotations computed using a z-y-x Cardan sequence relative to the global frame. Group differences came from general linear models with height and mass as covariates.
- **Table 1 values (male | female; ° unless stated).** These are the most complete published reference values for cricket power-hitting kinematics.

| Parameter | Male | Female |
|---|---|---|
| Ball launch speed (m/s) | 33.5 ± 2.6 | 27.3 ± 2.8 |
| Carry (m) | 80.7 ± 10.0 | 57.7 ± 8.8 |
| Max bat speed (m/s) | 28.4 ± 2.5 | 22.6 ± 2.3 |
| Bat angle DS | −167.4 ± 16.5 | −164.0 ± 23.9 |
| Bat angle IMP | 21.0 ± 7.0 | 16.8 ± 8.2 |
| Bat rotation DS→IMP | 188.4 ± 20.0 | 180.7 ± 25.0 |
| Bat COM height DS (m) | 1.24 ± 0.10 | 1.21 ± 0.13 |
| Wrist cocking DS | 119.3 ± 11.8 | 118.7 ± 12.2 |
| Wrist cocking IMP | 162.1 ± 8.5 | 168.9 ± 10.4 |
| Wrist uncocking min→IMP | 57.5 ± 14.7 | 61.9 ± 14.4 |
| Lead elbow DS | 121.2 ± 10.8 | 133.7 ± 27.5 |
| Lead elbow IMP | 150.9 ± 13.7 | 130.8 ± 27.1 |
| Rear elbow DS | 56.1 ± 8.1 | 65.4 ± 16.2 |
| Rear elbow IMP | 126.3 ± 12.5 | 112.5 ± 10.6 |
| **Lead elbow extension DS→IMP** | **29.7 ± 12.0** | **−3.0 ± 23.5** |
| Rear elbow extension DS→IMP | 70.2 ± 13.4 | 47.1 ± 17.8 |
| Pelvis transverse angle IMP | −5.1 ± 8.6 | −3.9 ± 10.1 |
| Thorax transverse angle IMP | −6.7 ± 13.5 | −4.0 ± 12.5 |
| **X-factor DS** | **17.6 ± 8.3** | **12.4 ± 10.1** |
| X′-factor DS (frontal plane) | 22.3 ± 7.0 | 14.3 ± 8.5 |
| **Max X-factor DS→IMP** | **24.9 ± 6.8** | **19.3 ± 7.6** |
| Max X′-factor DS→IMP | 24.2 ± 8.1 | 16.2 ± 9.1 |
| **X-factor stretch DS→max** | **7.2 ± 4.4** | **7.0 ± 5.3** |
| **X-factor reduction max→IMP** | **23.3 ± 7.2** | **19.6 ± 8.3** |
| X′-factor reduction max→IMP | 19.3 ± 6.8 | 17.4 ± 7.2 |
| COM A-P displacement min→IMP (m) | 0.37 ± 0.11 | 0.46 ± 0.23 |
| Lead knee angle IMP | 141.6 ± 14.1 | 146.1 ± 14.6 |
| Lead knee extension SE→IMP | −4.1 ± 12.0 | −0.1 ± 9.7 |
| Base length IMP (m) | 0.81 ± 0.10 | 0.82 ± 0.10 |

*(I mapped the columns to the parameter list by hand from the PDF text. The values I cross-checked against the text all match: X-factor DS, lead elbow extension, bat angle IMP, rear elbow IMP and X-factor reduction.)*

- **Hypothesised effects (men > women).**

| Parameter | β | Effect size | p |
|---|---|---|---|
| X-factor DS | 1.14 | moderate | 0.030 |
| Lead elbow extension | 1.28 | large | 0.008 |
| Wrist uncocking | −0.14 | — | 0.819 (no difference) |

- **Exploratory effects.** Bat angle at impact, rear elbow at impact, and X-factor reduction max→IMP (β = 1.197, p = 0.044) were also larger in men.
- **Points relevant to the app.**
  - Implied X-factor at impact is close to 0° for men (about 24.9 − 23.3). Pelvis and thorax are both near −5° to −7° at impact, so the separation is almost fully released by impact.
  - There was "no clear difference in these torso rotational parameters" between university and international batters (Figs 3–4). **X-factor should not be used as a skill-level classifier.**
  - Eight of the 15 women, and none of the men, **flexed** the lead elbow during the downswing (range −7° to −34°). The authors read this as a more "checked drive" solution. They attribute it to several constraints: strength, bat moment of inertia, smaller boundaries and coaching history. Female batters should not be scored against male norms.

### 1.4 Other Loughborough / Suffolk / ECB power-hitting work

- **Alway, Peploe, King, Wedatilake, Finch & McErlain-Naylor (2022).** *Elite female cricket power-hitting batting technique differs between fast and spin bowling deliveries.* ISBS 40, Liverpool. [FT, 4-page proceedings paper]
  - **Participants and task.** 6 elite female internationals (62 ± 36 T20I caps) faced a BOLA machine at 29.1 m/s ("fast") and a Merlyn machine at 20.1 m/s ("spin"). They hit straight for maximum carry.
  - **Sign convention, stated explicitly.** X-factor is positive when the thorax is rotated more towards the dominant-batting-hand side than the pelvis. For a right-hander this means the shoulders are more closed than the hips.
  - **X-factor results (Table 2)**

| Measure | Fast | Spin |
|---|---|---|
| Top of DS | median 20 (IQR 20–23)° | 17 (12–18)° |
| Max | 27 ± 7° | 29 ± 5° |
| At impact | **−7 ± 7°** | −6 ± 9° |
| DS→max | 8 ± 6° | 14 ± 9° (p = 0.086) |
| Max→impact | −34 ± 10° | −35 ± 7° |

  - **Downswing duration: 0.21 ± 0.03 s (fast) and 0.22 ± 0.03 s (spin).**
  - Carry was 66.8 ± 5.9 m against fast and 71.4 ± 5.8 m against spin (p = 0.023). Max bat velocity was 23.5 ± 2.9 and 24.4 ± 1.8 m/s.
  - The negative X-factor at impact means the shoulders had rotated **past** the hips by impact.
- **McErlain-Naylor, Peploe, Grimley, Harland & King (2020).** *The effect of delivery method on cricket batting upper-body kinematics.* ISBS 38(1): 664–668. [FT]
  - 14 men played drives and pulls against a bowler, a Sidearm thrower and a bowling machine.
  - The BASES summary below gives the main X-factor-related finding: in the pull shot, frontal-plane pelvis–thorax separation at the top of the backswing was **greatest against a live bowler and lowest against the machine**. The authors suggest that late visual information restricts proximal torso rotation.
  - **App implication:** X-factor measured against a bowling machine or side-arm thrower may not match match-play values.
- **McErlain-Naylor, Peploe, Felton & King (2022).** *Hitting for Six: Cricket Power Hitting Biomechanics.* The Sport and Exercise Scientist (BASES), Issue 71, pp. 18–19. [FT] This is a plain-language summary of the programme.
  - It describes the 2019 separation as being at "the top of the backswing".
  - It defines a "sweet region" within 2 cm across the bat and 4.5 cm along it, inside which ball speed falls by less than 6% and direction errs by less than 10°.
  - It advises that players "should not [gain bat speed] at the expense of accurate impact locations".
- **Peploe et al. (2018), J Sports Sci 36(12): 1407–1414** (impact location) [ABS + intro read]. Same 239 shots. The source of the "sweet region" above.
- **McErlain-Naylor et al. (2019), WCSMC abstract** [FT, 1 page]. An early version of the male/female comparison (Vicon at 400 Hz). It reported males with greater **frontal-plane** separation at DS, and found that females had longer downswing durations.
- **Peploe (2016).** *The kinematics of batting against fast bowling in cricket.* PhD thesis, Loughborough (dspace.lboro.ac.uk/2134/22336). **Not accessed**: the CORE copy sits behind a bot-check page. [UNVERIFIED for content]
- **Peploe, King & Harland (2014), Procedia Engineering 72: 220–225** (drives against different delivery methods). Not read. Cited elsewhere for realistic drive bat speeds of about 18.9–20.8 m/s [SEC].

---

## 2. X-factor in general

### 2.1 Origin and the "X-factor stretch"

- **McLean, J. (1992). "Widen the gap." Golf Magazine, 49–53.** Golf instructor Jim McLean coined "X-factor" for the difference between shoulder turn and hip turn at the top of the backswing. This is a magazine article [SEC; cited in every paper above].
- **Cheetham, Martin, Mottram & St Laurent (2001).** *The importance of stretching the "X-Factor" in the downswing of golf: the "X-Factor Stretch".* In *Optimising Performance in Golf* (pp. 192–199). [SEC, abstract-level via search summaries; full text not accessed]
  - X-factor at the top of the backswing did **not** differ significantly between highly skilled and less skilled golfers.
  - The early-downswing **increase** (the "stretch") was larger in skilled golfers: about 19% versus about 13%, p ≈ .02.
  - The authors concluded that the stretch matters more than the top-of-backswing value.
- **TPI (Titleist Performance Institute)** article [FT]. It defines X-factor as shoulder turn minus hip turn at the top, and the stretch as the further increase when the hips start down before the shoulders. It quotes a TPI Tour average of about 42° at pelvis transition and a stretch of about 5°. These are the vendor's own figures [SEC-quality].

### 2.2 How biomechanists define and compute it

- **Segment-angle (Cardan) method.** Pelvis and thorax orientations come from 3-marker technical frames. Each segment's rotation about the global vertical axis is extracted, and X-factor is the difference. Alternatively, the thorax-relative-to-pelvis joint angle is decomposed. Peploe et al. used global z-y-x Cardan angles (Baker, 2001).
  - **Joyce, Burnett & Ball (2010)** [ABS] compared Cardan orders against visual estimates and high-speed video. They recommend a **lateral bending / flexion-extension / axial rotation (ZYX) order** for X-factor and lower-trunk measurement.
- **Line-projection (plane-based) method.** The hip line (e.g., ASIS–ASIS or the hip joint centres) and the shoulder line (acromion–acromion) are each projected onto the horizontal plane, or onto a functional swing plane, and the angle between them is measured.
- **These methods do not agree.**
  - **Kwon et al. (2013)** [ABS] studied 18 skilled golfers at 250 Hz. They compared a conventional plane-based method, a functional-swing-plane method and a Cardan relative-orientation method. The methods produced **significantly different values** (p < 0.001). The conventional method gave "substantially larger" values during the untwisting phase. **None of the X-factor parameters correlated directly with maximum clubhead velocity.**
  - **Brown, Selbie & Wallace (2013)** [ABS] studied 19 golfers with three methods. They found significant differences at swing events, and the mappings between methods were **subject-dependent**. They recommend a joint-angle approach.
  - **Bourgain et al. (2022)** [ABS], a systematic review of 92 golf-kinematics papers, found that methodological inconsistency prevents generalisation and produces contradictory results.
- **Shoulder line is not the thorax.** The acromion line moves with the scapulae, through protraction and retraction, so a "hip–shoulder" angle is not the same as a "pelvis–thorax" angle. **Han et al. (2019)** [ABS] track the hip line, the thorax and the shoulder line separately for this reason.
- **Typical values (reported):**

| Context | Value | Source |
|---|---|---|
| Golf, top of backswing | 60 ± 7° (professionals, "trunk rotation") | Zheng et al., 2008 [ABS] |
| Golf, maximum | 62 ± 8° | Myers et al., 2008, as cited by Peploe |
| Golf, TPI transition | ~42° | TPI |
| Baseball batting, pre-contact maximum | 19 ± 8° | Fleisig et al., 2013, as cited by Peploe [SEC] |
| Baseball batting, absolute maximum (follow-through, after contact) | 46 ± 9° | Fleisig et al., 2013 [ABS] |
| Baseball pitching, ~front-foot landing | 55 ± 6° | Fleisig et al., 2013 [ABS] |
| Tennis forehand | 23 ± 8° and 30 ± 7° | Landlinger; Seeley, as cited by Peploe [SEC] |
| Cricket power hitting, maximum | ~19–29° | §1 |

  Fleisig et al. (2013) studied professional players (n = 40) at 240 Hz and defined trunk axial rotation as the pelvis–upper-trunk angle in the transverse plane. In batting, peak trunk angular acceleration was 7,200 ± 2,800 °/s². The abstract's batting maximum of 46 ± 9° falls in the follow-through after contact. **I could not access the full text to reconcile this with the 19 ± 8° pre-contact figure Peploe cites** [UNVERIFIED].

### 2.3 Kinematic sequence and the stretch-shortening-cycle rationale

- **Proximal-to-distal sequencing.**
  - **Putnam (1993)** [ABS] explains sequencing through motion-dependent interaction between linked segments. Forward acceleration of the proximal segment makes the distal segment lag, and the distal segment is then accelerated largely by that interaction.
  - **Tinmark et al. (2010)** [ABS] found a significant proximal-to-distal temporal order and successive increases in peak angular speed (pelvis → upper torso → hands) in every shot condition, for 45 golfers.
  - **Welch et al. (1995)** [ABS] reported, in baseball, hips peaking at **714 °/s** and then shoulders at **937 °/s**, with bat speed of **31 m/s**. Front-foot force reached 123% of body weight.
  - **Escamilla et al. (2009)** [ABS] found adult hitters had greater peak upper-torso angular velocity than youth (**857 vs 717 °/s**), greater lead-elbow extension velocity (752 vs 598 °/s) and greater bat speed (30 vs 25 m/s). Adults also extended the lead knee through a larger range during bat acceleration (59° vs 32°).
- **The sequence is not universal.** **Han et al. (2019)** [ABS] studied 74 skilled golfers (handicap ≤ 3). The backswing and transition sequences were largely proximal-to-distal, but the **downswing sequence was inconsistent and segment peaks were not significantly separated**. Separation "style" changed the sequence.
- **SSC rationale.** Stretching the trunk rotators eccentrically just before the concentric uncoil is proposed to raise force and power (Komi, cited by Peploe 2019 and McErlain-Naylor 2021).
  - **Myers et al. (2008)** [ABS], with 100 recreational golfers, found that larger separation at the top and greater maximum separation moderately correlated with ball velocity (r ≥ 0.50), as did separation velocity.
  - **Lamb & Pataky (2018)** [ABS] found X-factor did **not** change with club or effort, but X-factor *stretch* did. Coupling showed SSC-like behaviour late in the downswing, with "substantial inter-individual" variability.
  - **The SSC explanation remains a hypothesis.** None of these studies measured muscle-tendon behaviour.

### 2.4 Is more better?

The evidence does not support "more X-factor is always better".

- In cricket the evidence is **cross-sectional, between players, with n = 20** (Peploe 2019). X-factor DS alone explains **28%** of the variance in maximum bat speed. No intervention study has shown that increasing X-factor increases a batter's bat speed or carry.
- In golf, X-factor parameters were **not directly related** to clubhead velocity in skilled golfers (Kwon 2013). Axial rotation flexibility did not translate into more X-factor (Joyce 2017, J Sports Sci) [ABS]. In Joyce (2017, Hum Mov Sci) [ABS], it was lower-trunk X-factor **stretch**, not peak X-factor, that entered the 5-iron model.
- Lephart et al. (2007) [ABS] ran an 8-week golf conditioning programme. Club and ball speed and carry improved while upper-torso and pelvic rotation magnitudes **decreased** at some events. The gain was attributed to greater upper-torso rotational *velocity*.
- In cricket, no difference in torso rotation parameters was seen between university and international batters (McErlain-Naylor 2021). Delivery method changes separation (McErlain-Naylor 2020).

### 2.5 Injury caution (mainly golf; no cricket-batting injury link found)

- **Gluck, Bendo & Spivak (2008)** [ABS] review low back pain in golf. Some studies suggest coaching a "classic" swing (smaller hip–shoulder differential) and improving trunk flexibility may help. The authors note a **lack of controlled trials** separating swing change from rehabilitation.
- **Lindsay & Horton (2002)** [ABS] compared 6 professional golfers with low back pain and 6 without. Those with pain had less available trunk rotation and so swung into relatively "supramaximal" spinal rotation. They also showed more flexion at address and more side-bending.
- **Joyce et al. (2010)** [ABS] state that increasing X-factor "may also increase the risk" of low back pain.
- **Fleisig et al. (2013)** [ABS] found that in baseball batting, peak trunk rotation and angular acceleration occur in the **follow-through after contact**. That is the most demanding instant for the spine.
- **App implication:** do not reward ever-larger separation, and add a general caution for batters with back pain. No cricket-batting injury threshold exists.

---

## 3. Dr Mian Muhammad Awais, LUMS

What I could verify:

- **Role.** **Professor, Department of Computer Science, Syed Babar Ali School of Science and Engineering (SBASSE), LUMS** (LUMS faculty profile lums.edu.pk/lums_employee/516; SBASSE faculty listing). No administrative role is listed on the profile.
- **Background.** PhD from **Imperial College, University of London**. Before joining LUMS he worked on EU R&D projects for a UK SME. His profile lists research interests from his PhD: online models for parametric estimation of solid-fuel-fired industrial boilers, and Krylov-subspace iterative methods (oblique projection, model reduction). The profile's publications table is empty.
- **Publication record** (OpenAlex author record A5101946543 with LUMS affiliation; ORCID 0000-0002-2567-3565 exists but lists no works). The work is mainly in machine learning and soft computing: boosting and neural networks (e.g., AdaBoost-based ANN learning, *Neurocomputing* 2017), neuro-fuzzy systems, evolutionary algorithms (including "Peircean" EAs), case-based reasoning for autonomic systems and DBMS, software-defect prediction, Arabic speech recognition and e-governance.
- **Cricket-related work (verified on arXiv and Crossref).**
  - **Ayub, M. S., Ullah, N., Ali, S., Khan, I. U., Awais, M. M., Khan, M. A., & Faizullah, S. (2023/2024).** *CAMP: A context-aware cricket players performance metric.* **Journal of the Operational Research Society, 75(6), 1140–1156.** doi:10.1080/01605682.2023.2237530; arXiv:2307.13700.
    - It is a **data-mining player-rating metric built from match and scorecard data**. It uses no video or biomechanics.
    - It was evaluated on limited-overs matches from 2001–2019. CAMP's top two players included the official Man of the Match in **83% of 961 games**, which the authors report outperforms a Duckworth-Lewis-Stern-based contribution measure.
- **Video-analysis work (not sport).** He co-authored a multi-view **Pakistani Sign Language fingerspelling video dataset**:
  - *PSL-CFRT*, ITIKD 2025, doi:10.1109/itikd63574.2025.11005359
  - a spatio-temporal video segmentation and deep-learning framework for continuous PSL fingerspelling, ICIT 2026, doi:10.1109/icit68548.2026.11577710

  The lead authors on both are at FAST-NUCES.
- **Not found.** I found no paper, project or student work by him on cricket biomechanics, pose estimation or cricket video analysis. Searches covered OpenAlex (LUMS-affiliated works with "cricket", "batting" and "sports video"), arXiv, his LUMS profile and general web search. DBLP and Google Scholar were not reachable (bot-check). **[UNVERIFIED: any cricket-video or pose-estimation project of his not indexed in these sources]**
- **Do not confuse him with "Dr Muhammad Awais"**, Assistant Professor (Research) at LUMS's Centre for Water Informatics & Technology (WIT), who is a different person.

---

## 4. Measuring X-factor from one phone camera

### 4.1 What MediaPipe Pose actually gives you

- **33 landmarks.** The relevant ones are shoulders 11/12, hips 23/24, elbows 13/14, wrists 15/16, knees 25/26, ankles 27/28, heels 29/30, foot index 31/32 and nose 0 (Pose Landmarker docs) [FT].
- **Normalised image landmarks.** x and y are in image units. z is depth relative to the hip midpoint, with smaller values closer to the camera, on "roughly the same scale as x" (legacy MediaPipe Pose docs) [FT].
- **World landmarks** are in metres, with the origin at the hip midpoint [FT].
- **Visibility and presence** are given as probabilities [FT].
- **Where the 3D comes from (Grishchenko et al., 2022, BlazePose GHUM Holistic)** [FT]. The 3D "ground truth" used for training was produced by **fitting the GHUM body model to 2D annotations**, plus annotator depth-ordering labels. These labels cut depth-ordering errors during fitting from 25% to 3%.
- **Reported accuracy.**
  - BlazePose Heavy: 3D mean absolute error **36 mm** (Full: 39 mm; Lite: 45 mm). This was measured on a **yoga** test set with the person 2–4 m from the camera, **against those GHUM fits, not against motion capture**.
  - The GHUM lifter scored MPJPE 121 mm (78 mm after Procrustes alignment) on a separate 10,000-image test set.
  - None of these numbers is a validated rotation accuracy.
- **Person detection relies on the face.** BlazePose uses a face detector as a proxy person detector and assumes the head is visible (Bazarevsky et al., 2020) [SEC via search summary of the arXiv paper]. A helmet grille, or filming from behind the batter, may hurt detection and tracking. **[UNVERIFIED for helmets specifically]**

### 4.2 Evidence on monocular rotation accuracy

No validation study of **monocular** pelvis–thorax (or hip–shoulder) transverse-plane separation in cricket batting exists. I also found none for baseball hitting or golf. The closest evidence:

- **Ingwersen et al. (2023)**, NLDL workshop, DTU and TrackMan [FT]. Four monocular 3D models (VIBE, TCMR, HMR, SPIN; *not* MediaPipe) were tested on golf swings against marker-based capture.
  - Errors were "too erroneous to be used for any kinematic analysis".
  - Depth (z) error was "significantly larger" than in-plane error.
  - The models appeared to **rotate the whole person** as the golfer bent forward, which preserves the 2D projection but gives the wrong 3D pose.
  - The predicted kinematic sequence put thorax and arm peaks at impact rather than about 120 ms before. The authors note this "would lead to a wrong conclusion" in coaching.
  - PA-MPJPE, the usual benchmark metric, hides rotation errors.
- **Oyama et al. (2017)** [ABS] compared 2D video angles with 3D motion capture in 30 high-school pitchers, using two high-speed cameras. Reliability was high, but only one trunk angle had high validity. 2D angles "are not necessarily anatomically correct".
- **Murugan et al. (2025)** [ABS] compared MediaPipe BlazePose with other monocular 3D models for ergonomic posture. Camera position mattered: the side view had the lowest error. Another model, VideoPose3D, beat BlazePose.
- **Yue et al. (2026), JMIR Rehab** [ABS] tested single-camera BlazePose Heavy on knee flexion, a sagittal angle filmed from the side.
  - About 16% of dynamic frames failed the confidence gate.
  - Squat ICC was 0.77 with gating but 0.43 without (RMSE 25.4°).
  - Even this easier angle supported only "screening-level" use.
- **OpenCap (Uhlrich et al., 2023)** [ABS] gets usable 3D kinematics from **two or more** smartphones. This is a reminder that the validated phone-based route is multi-view.
- **Pelvis transverse error after fine-tuning a 2D model.** A 2026 *Computer Methods in Biomechanics and Biomedical Engineering: Imaging & Visualization* paper ("From sparse to dense…") reportedly found pelvis transverse error of about 7.9° even after fine-tuning. The pelvis was its worst segment, attributed to depth. **[UNVERIFIED: publisher returned 403; known from a search snippet only]**
- **Sportsbox AI** (single-phone 3D golf) markets X-factor from one video. **No peer-reviewed validation was found.** [vendor claim only]

### 4.3 Back-of-envelope error budget (my derivation, not from literature)

- For a segment line of length L, independent depth errors e at each end give an orientation error of about √2·e/L radians.
- With e ≈ 36 mm (BlazePose's best-case yoga figure):
  - shoulder line, L ≈ 0.35–0.40 m: about **7–8°**
  - hip landmarks, which approximate hip joint centres and are much closer together (L ≈ 0.15–0.25 m, **approximate**): about **12–19°**
- Combined, X-factor error is of order **±15°**, which is the same size as the quantity being measured (17–25°).
- Real errors are partly correlated, for example a whole-body rotation bias. Correlated errors partly cancel in the difference, but they bias absolute segment angles. Fast motion, loose clothing, pads and occlusion by the arms and bat make things worse.
- **Conclusion:** single-frame absolute X-factor from MediaPipe world landmarks should be treated as **low confidence** unless it is checked against something else.

### 4.4 The apparent-width (foreshortening) method

- **The idea.** A horizontal segment of true width W, rotated by θ away from parallel to the image plane, projects to an observed width of about W·cos θ. So θ ≈ arccos(w_obs / W).
- **Front-on (bowler's end) camera.** In stance the batter is side-on, so the shoulder line points roughly along the camera axis. With θ measured from side-on, w_obs ≈ W·|sin θ|. The derivative W·cos θ is largest near side-on, so this view is **most sensitive exactly where X-factor at the top of the backlift is measured** (both lines close to side-on) and least sensitive near chest-on. W can be estimated from the widest frames as the batter opens up in the follow-through.
- **Side-on (square-leg / point) camera.** The shoulder and hip lines are almost parallel to the image plane in stance. Here w_obs ≈ W·cos θ, which is **flat near θ = 0**: a 10° rotation from side-on changes apparent width by only about 1.5%. The method is therefore **insensitive at the key DS instant**, though better near chest-on at impact.
- **Error sources common to both views:**
  1. **Sign ambiguity.** The method cannot tell open from closed. Resolve this from the image x-order of the left and right landmarks, or from MediaPipe z. Both fail if the model **swaps left and right**, which is common in profile views.
  2. **Unknown W.** It needs calibration, and the clamp near |r| = 1 is noisy.
  3. **Perspective scale change.** The batter strides about 0.7–0.8 m toward or across the camera (stride ≈ 0.68–0.72 m in Stretch, 1998; base length ≈ 0.81 m at impact in McErlain-Naylor, 2021). At 5 m that changes image scale by about 15%. At 20 m it is about 4%. Widths need normalising by a body length that is not itself foreshortened.
  4. **Trunk lean and lateral flexion.** X′-factor in the frontal plane is about 22° (McErlain-Naylor 2021), so the lines are not horizontal.
  5. **Shoulder line ≠ thorax.** Scapular motion is large when the arms are wound up in the backlift. My expectation is that this inflates apparent separation at DS relative to Vicon thorax values. **[UNVERIFIED]**
  6. **Arms, bat and pads occlude** hips and shoulders.

### 4.5 Which camera view is best?

| View | Transverse rotation at DS / top of backlift | Other variables | Main problems |
|---|---|---|---|
| **Front-on, from the bowler's end, camera on the pitch line at about hip height** | **Best of the three.** Hip and shoulder lines run roughly along the optical axis, so foreshortening is most sensitive; the left/right image order gives the sign. | Head position over the front foot, base width, lateral weight shift, bat path through the line | Batter moves toward the camera (scale); depth along the camera axis is the hardest axis for MediaPipe; the bowling machine or bowler may block the view; in nets the camera must sit behind the machine. |
| Side-on (square leg / point) | Worst at DS: lines are parallel to the image plane, foreshortening is insensitive and the sign is ambiguous | **Best for sagittal variables:** front-knee angle, stride length, backlift height, lead-elbow extension (partly), forward COM/head travel, timing events | Left/right swaps in profile; far-side limbs are occluded. |
| Behind (wicket-keeper's end) | Same geometry as front-on (mirrored) | Shoulder alignment and load from behind | **Face not visible** (BlazePose detector relies on the face); keeper and stumps in the way; mostly impractical. |

**Recommendation.** Make **front-on the primary view** for X-factor and ask for a **second, optional side-on clip** for sagittal metrics. A single side-on clip should never produce an X-factor number. (This is an inference from geometry plus the evidence above. There is no cricket validation study.)

### 4.6 Frame rate and timing

- Downswing duration is about **0.21 ± 0.03 s** (elite female; Alway 2022). Men's downswings are shorter: the WCSMC 2019 abstract reports longer downswings in females.
- At 30 fps the whole downswing spans only **about 6 frames**. At 60 fps it is about 13, at 120 fps about 25 and at 240 fps about 50.
- X-factor falls about 34° from its maximum to impact (Alway 2022) within that window. That is at least **about 5° per frame at 30 fps** and under 1° per frame at 240 fps.
- **Require ≥ 60 fps for any X-factor timing.** Prefer 120–240 fps slow-motion, and use a short shutter or good light to limit blur. **Do not report kinematic-sequence timing (pelvis-vs-thorax peak order) below 120 fps.** This threshold is a design recommendation, not a validated cut-off.

---

## 5. Other measurable power-hitting variables

Evidence strength: **A** = cricket power-hitting regression or group difference; **B** = cricket descriptive data or other-sport evidence; **C** = coaching lore or no evidence.

| Variable | What the literature says | Cricket reference values | Evidence | Pose-measurable? |
|---|---|---|---|---|
| **X-factor at DS** (top of backlift) | Best single predictor of max bat speed between players: 28%, β 0.147 m/s per ° (Peploe 2019). Larger in men than women (McErlain-Naylor 2021). | M 17.6 ± 8.3°, F 12.4 ± 10.1° (2021); elite F 20 (20–23)° fast, 17 (12–18)° spin (Alway 2022) | **A** (cross-sectional, n = 20) | Front-on view only, low–moderate confidence |
| **Max X-factor** (DS→IMP) | Top predictor in the 2017 analysis (38.4%) | 25 ± 6° (Peploe 2019); M 24.9 ± 6.8°, F 19.3 ± 7.6°; elite F 27–29° | **A/B** | As above |
| **X-factor stretch** (DS→max) | Golf: larger in skilled players (Cheetham 2001). Cricket: no regression link. | M 7.2 ± 4.4°, F 7.0 ± 5.3°; elite F 8 ± 6° / 14 ± 9° | **B** | Very hard: a 7° change is inside the error band |
| **Separation release** (max→IMP) | Exploratory difference: men > women (p = 0.044) | M 23.3 ± 7.2°, F 19.6 ± 8.3°; at impact about 0° (M) or −7 ± 7° (elite F) | **B** | Moderate as a direction-of-change measure |
| **Lead elbow extension during downswing** | Second predictor of bat speed (Peploe 2019). Large male–female difference; 8/15 women flexed (2021). | M 29.7 ± 12.0°, F −3.0 ± 23.5°; lead elbow at DS 121.2 ± 10.8° (M) | **A** | Elbow flexion from 3 landmarks is easier than axial rotation, but still view-dependent; also blocked by the bat and the other arm |
| **Wrist uncocking** | Third predictor (Peploe 2019) | M 57.5 ± 14.7°, F 61.9 ± 14.4° | **A** | **No**: needs the bat's long axis, which MediaPipe does not track. **Withhold.** |
| **Front-knee angle at impact / "braced front leg"** | Not a bat-speed predictor in cricket (Peploe 2019). Knee slightly flexes from SE to IMP on average. In baseball, adults extend the lead knee more (Escamilla 2009) and pros block with it (Welch 1995). | Lead knee at IMP: M 141.6 ± 14.1°, F 146.1 ± 14.6°; extension SE→IMP −4.1 ± 12.0° (M) | **B** (other sport); **null in cricket** | Yes, side-on view, moderate confidence. Show as descriptive only. |
| **Stride length / base width** | Not a bat-speed predictor (Peploe 2019). Drives: stride 0.68 m vs 0.72 m for forward defence (provincial batters; Stretch 1998). | Base length at IMP: M 0.81 ± 0.10 m, F 0.82 ± 0.10 m (feet-COM distance) | **B** | Yes, best side-on or front-on; normalise to height. Descriptive. |
| **Backlift height / bat COM height at DS** | Not in the regression. Drives use a higher backlift than forward defence (0.74 vs 0.65 m; Stretch 1998). A lateral backlift is more common at higher levels (Noorbhai & Noakes 2019: 75% of SA internationals vs 37–38% of lower levels; review in Noorbhai 2020) but not linked to bat speed. | Bat COM height at DS: M 1.24 ± 0.10 m, F 1.21 ± 0.13 m | **B/C** for power | Hands height only (no bat); low confidence for bat height |
| **Hands speed** (bat-speed proxy) | Bat speed drives ball speed (Peploe 2019). In baseball, hand and bat speed both rose with training (Szymanski 2007). **No cricket validation of wrist-landmark speed against bat speed.** | Max bat speed: M 27–28.4 ± 2.5 m/s, F 22.6 ± 2.3 m/s (bat, not hands) | **C** for the proxy | Yes, wrists 15/16. **Report only relative, within-player changes** (world-landmark scale is approximate). |
| **Downswing duration** (DS→IMP) | Women longer than men (WCSMC 2019). No difference between fast and spin in elite women. | Elite F 0.21 ± 0.03 s / 0.22 ± 0.03 s (Alway 2022) | **B** | Yes, if ≥ 60 fps and DS/impact are detectable |
| **Head position / stability** | In the off-drive, skilled batters' heads were further forward of the base centre and their COM further forward at contact (Taliep 2007, shadow batting, n = 20). No power-hitting evidence. | — | **C** for power hitting | Nose/head landmark relative to the front foot, front-on or side-on; descriptive |
| **Forward COM shift** | Not predictive (Peploe 2019) | COM A-P min→IMP: M 0.37 ± 0.11 m, F 0.46 ± 0.23 m; elite F stance→IMP 0.35 ± 0.12 m (fast) vs 1.17 ± 0.19 m (spin) | **B** | Hip-midpoint proxy only |
| **Pelvis and thorax angular velocities and sequence** | Golf and baseball support proximal-to-distal peaks (Welch 1995: hips 714 °/s → shoulders 937 °/s; Tinmark 2010), but not every skilled golfer shows it (Han 2019). **No cricket data** in the papers read. Monocular models got the golf sequence wrong (Ingwersen 2023). | — | **B** (other sports) | **Do not show** until validated. Requires ≥ 120 fps and a front-on view. |

---

## 6. Coaching cues and drills (with caveats)

Most published cricket power-hitting coaching is practitioner opinion. The research supports *what* differs between harder and softer hitters, not *how* to train it. No cricket intervention study has shown that a drill increases X-factor or bat speed.

**Research-anchored cues** (derived from what correlates with bat speed in Peploe 2019 and McErlain-Naylor 2021; phrasing is mine):

1. **"Hips lead, shoulders wait."** At the top of the backlift, the front hip has started opening toward the bowler while the chest stays side-on. This is the positive-X-factor position described in Peploe (2019).
2. **"Then let it go."** By impact the separation is used up: about 0° in men and slightly negative in elite women. Holding the shoulders closed through the ball is not the target.
3. **"Long front arm through the ball."** The lead elbow extends during the downswing (about 30° on average in men). This was the second-strongest predictor.
4. **"Late hands / late release."** Wrist uncocking late in the downswing was the third predictor. It cannot be measured by the app.
5. **"Middle first, speed second."** Impact location explained more of the variance in ball speed than bat speed did (Peploe 2019; BASES 2022 summary).

**Practitioner methods** (reported, not validated):

- **Julian Wood** (ex-Hampshire; power-hitting coach to England and others):
  - He emphasises using the **back hip** and channelling power from the legs and torso "out through the hands", and an efficient swing plane.
  - He uses **overload and underload bats** (bats 20%, 40% and over 60% heavier than standard, used for about 20% of balls), heavy and light balls, and thin "hurling sticks" for hand speed.
  - He measures hand speed and exit speed with radar.
  - Sources: Burnett, cricket.com.au 2017; Wigmore, *The Cricket Monthly* 2021 [FT]. Sales pages for his course claim elite T20 hitters show 35–50° of separation. **[UNVERIFIED vendor claim; inconsistent with the 19–29° measured in the lab]**
- **Liam Livingstone** says his "power comes from my back hip". England coaches narrowed his stance. Wigmore 2021 [FT].
- **Faf du Plessis** observes that batters get power from different sources: hips (like a golfer), hands and backlift, or legs (like a boxer). This is a useful reminder that individual solutions differ. Wigmore 2021 [FT].
- **Separation screens from golf (TPI)** [FT for the pelvic test page]:
  - In the **Pelvic Rotation Test**, the athlete turns the pelvis with the upper body still.
  - In the **Torso Rotation Test**, the athlete turns the thorax with the pelvis still.
  - If the athlete cannot separate even when the coach holds the other segment, the limit is mobility. If they can separate with help, the limit is stability or control.
  - Useful as an off-field **screen** before cueing separation; there is no cricket validation.
- **Strength and conditioning**, with indirect evidence:
  - **Szymanski et al. (2007)** [ABS] gave high-school baseball hitters 12 weeks of resistance training plus rotational medicine-ball work. This group improved bat-end speed (+6.4% vs +3.6%) and hip and shoulder angular velocities more than resistance training alone.
  - **Hardy et al. (2025)** [ABS] tested 29 professional female cricketers. Bat speed correlated with 1RM bench pull (r = .70), rotational medicine-ball push velocity (r = .65 dominant side) and isometric mid-thigh pull (r = .47). Together these explained 52.7% of the variance.
  - **Lephart et al. (2007)** [ABS] ran an 8-week golf programme. Club and ball speed rose through faster upper-torso rotation, not larger rotation.

**Caveats to show alongside any cue:**

- The cricket link between separation and bat speed comes from **between-player** data (n = 20, mixed abilities). It does not show that one player increasing separation will hit further.
- Golf evidence is mixed (Kwon 2013; Joyce 2017; Lamb & Pataky 2018). Several golf studies favour the *stretch* or *velocity* over peak magnitude.
- Separation differs with delivery method (bowler vs machine) and between men and women. There was no clear difference between university and international batters.
- Large forced trunk rotation is associated with low back pain in golf, although evidence quality is low (Gluck 2008; Lindsay & Horton 2002). Batters with back pain should not be cued toward more rotation.

---

## Recommended definitions for the app

### A. Working definition: monocular hip–shoulder separation ("X-factor, video estimate")

Call the metric **"hip–shoulder separation (video estimate)"** in the UI, with "X-factor" as a secondary label. The lab X-factor uses thorax and pelvis segment frames from markers. The app uses shoulder and hip landmark lines from a single camera, so values are **not interchangeable** with the lab numbers.

1. **Segments.**
   - **Pelvis line** P: left hip (23) → right hip (24).
   - **Shoulder line** S: left shoulder (11) → right shoulder (12).
   - Use MediaPipe **world landmarks** (metres, hip-centred) for the 3D estimate and normalised image landmarks for the 2D cross-check.
2. **Vertical axis.** Prefer the phone's gravity vector from the accelerometer, recorded with the clip, rotated into the camera frame. As a fallback, require a level, upright phone on a tripod and use the camera's −y axis. As a further fallback, use the stance-phase mean of the mid-hip → mid-shoulder vector.
3. **Plane.** Project P and S onto the horizontal plane perpendicular to the vertical. Compute each line's heading as ψ = atan2(component along the camera optical axis, component along the image horizontal).
4. **Separation.** X(t) = wrap(ψ_S(t) − ψ_P(t)) × h, where h = +1 for a right-handed batter and −1 for a left-handed batter.
5. **Sign.** **Positive means the shoulders are more closed than the hips**: shoulders turned toward the wicket-keeper or off side, hips more open toward the bowler. This matches Peploe (2019) ("pelvis rotated more front on towards the bowler") and Alway (2022) ("thorax rotation towards the dominant batting hand side relative to the pelvis"). Negative means the shoulders have rotated past the hips, as is normal at or after impact.
6. **Wrap range.** Wrap differences to (−180°, +180°], then unwrap through time. Treat |X| > 60° before impact as **physiologically implausible** for cricket: the published maximum is 25 ± 6°, and ranges in the papers stay below about 45°. Such values most likely come from a left/right landmark swap or a depth flip, and the frame should be rejected.
7. **2D cross-check (front-on clips only).** Compute each segment's angle from apparent width, θ = arcsin(w_obs / W_ref), where W_ref is the 95th-percentile apparent width in the follow-through and the image x-order of the left/right landmarks gives the sign. **Withhold** the value if the 3D and 2D estimates differ by more than about 15° at the event. This threshold is a design choice to tune on pilot data.
8. **Events** (all detected from pose, so each needs its own confidence):
   - **Setup / stance:** the last 0.3 s window with low landmark speed before the backlift starts (wrists begin rising). Report X_stance as a **baseline**, because absolute values include any stance offset.
   - **Top of backlift (= DS, start of downswing):** the frame where the hands (wrist midpoint) reverse from moving back and up to moving forward and down. **This is a proxy.** The literature's DS is bat-based (the bat's angular velocity reverses), and the bat can keep looping after the hands turn (Stuelcken 2005). Report as "top of backlift (hands)".
   - **Front-foot contact (FFC):** the first frame after the stride where the front heel and toe (29/31 or 30/32) vertical velocity is about 0 and position is stable. This matches Peploe's "foot flat" (SE) rather than first touch.
   - **Max separation:** max X(t) between DS and impact (the literature's window).
   - **Impact:** preferably a **bat–ball audio transient** synchronised to the video. Otherwise use the frame of peak wrist speed or the lowest hand position ahead of the front foot. Flag as "estimated". Audio sync accuracy is unverified per device.
   - **Follow-through:** impact to the end of trunk rotation (hands highest or shoulders most open). Show it, but do not score it. Baseball shows peak trunk rotation and acceleration occur here (Fleisig 2013).
9. **Footage requirements** (else withhold):
   - front-on view with the camera within about ±15° of the pitch line
   - batter fully in frame
   - **≥ 60 fps** (≥ 120 fps for any timing metric)
   - landmark visibility ≥ 0.6 on 11/12/23/24 through DS→impact
   - no left/right swap detected
   - stable camera

   These thresholds are design proposals, not validated cut-offs.

### B. Metrics to show (8), with evidence notes and reference values

| # | Metric (UI name) | One-line evidence note | Reference values (source) | Confidence default |
|---|---|---|---|---|
| 1 | **Hip–shoulder separation at top of backlift** | The strongest single technique correlate of max bat speed between players in lab cricket power hitting (28% of variance, n = 20); measured in the lab with markers, not video. | M 17.6 ± 8.3°, F 12.4 ± 10.1° (McErlain-Naylor 2021); elite F 20° (IQR 20–23) (Alway 2022) | Low–medium (front-on only) |
| 2 | **Peak separation in the downswing** | The top predictor in the earlier analysis of the same data (38.4%); cricket values are far below golf's (~60°). | 25 ± 6° (Peploe 2019); M 24.9 ± 6.8°, F 19.3 ± 7.6° (2021); elite F 27 ± 7° (2022) | Low–medium |
| 3 | **Separation released by impact** (peak → impact) | Skilled hitters arrive at impact with the separation used up (shoulders level with or past the hips); men released more than women (exploratory). | M 23.3 ± 7.2°, F 19.6 ± 8.3° (2021); X at impact about 0° (M) or −7 ± 7° (elite F) | Medium (direction), low (magnitude) |
| 4 | **Lead-arm extension in the downswing** | The second technique predictor of bat speed; all 15 men extended, 8 of 15 women flexed. | M 29.7 ± 12.0°, F −3.0 ± 23.5° (2021) | Medium if the lead arm is visible |
| 5 | **Front-knee angle at impact** (+ change from FFC) | Descriptive only: not related to bat speed in cricket power hitting; on average the knee does not extend after foot-flat. | M 141.6 ± 14.1°, F 146.1 ± 14.6°; SE→IMP −4.1 ± 12.0° (M) (2021) | Medium (side-on); low front-on |
| 6 | **Base width at impact** (% of height) | Descriptive only: not related to bat speed. | 0.81 ± 0.10 m (M), 0.82 ± 0.10 m (F) between foot centres (2021); drive stride 0.68 m (Stretch 1998) | Medium |
| 7 | **Downswing time** (top of backlift → impact) | Context for timing, and a frame-rate sanity check; women's downswings are longer than men's. | Elite F 0.21 ± 0.03 s (fast), 0.22 ± 0.03 s (spin) (Alway 2022); no male value published in the papers read | Medium at ≥ 120 fps; withhold at < 60 fps |
| 8 | **Hands speed** (relative, your-best vs this swing) | A proxy only: bat speed (not hands) drives ball speed; there is no cricket validation of wrist speed against bat speed. Show % change, not m/s. | Lab bat speeds for context only: M 28.4 ± 2.5 m/s, F 22.6 ± 2.3 m/s (2021) | Low |

**Optional / experimental (hidden by default):**
- X-factor stretch: 7.2 ± 4.4°, which is smaller than the measurement error.
- Head position over the front foot at impact (Taliep 2007, off-drive).
- Pelvis→shoulder peak-velocity order. Needs ≥ 120 fps and a validation study first.

**Never shown:** wrist uncocking, bat speed, ball speed, launch angle, carry and impact location. The app has no bat or ball tracking.

### C. Claims the app must NOT make

1. **Causal claims.** "More separation will make you hit further" or "X-factor causes bat speed." The evidence is cross-sectional, between players, n = 20 (n = 30 for the sex comparison), from a bowling machine in a lab. It is an association, and no training study exists in cricket.
2. **Lab equivalence.** Presenting the phone number as the same quantity as the Vicon pelvis–thorax X-factor, or scoring it as a percentile of the lab values without saying the methods differ. Golf shows that methods alone change X-factor values and that the mappings between methods are subject-dependent (Kwon 2013; Brown 2013).
3. **"Optimal" or target X-factor.** No optimum has been established in cricket. In golf, the relationship with clubhead speed is inconsistent, and the stretch or velocity may matter more than the peak.
4. **Skill or talent rating** from separation. There was no clear difference between university and international batters (McErlain-Naylor 2021).
5. **Male norms applied to female batters**, or a female pattern called "wrong". The differences reflect several constraints and individual solutions.
6. **Injury risk** statements, such as "safe" or "dangerous" separation, or any medical advice. No cricket-batting data exists. Golf low-back-pain evidence is low quality, but it does justify a general caution.
7. **Bat speed, ball exit speed, carry, launch angle, or sweet-spot contact**, inferred from body landmarks.
8. **Wrist uncocking or bat-path metrics**: the bat is not tracked.
9. **Kinematic-sequence or timing claims** from footage below 120 fps, or any separation value from a side-on-only clip.
10. **Match-transferable values from machine or throw-down footage**, without noting that delivery method changes separation (McErlain-Naylor 2020; Alway 2022).

---

## References

### Cricket power hitting (Loughborough / Suffolk / ECB)
1. Peploe, C., McErlain-Naylor, S. A., Harland, A. R., & King, M. A. (2019). Relationships between technique and bat speed, post-impact ball speed, and carry distance during a range hitting task in cricket. *Human Movement Science, 63*, 34–44. https://doi.org/10.1016/j.humov.2018.11.004 · ScienceDirect: https://www.sciencedirect.com/science/article/abs/pii/S0167945718303026 · Accepted manuscript: https://www.stuartmcnaylor.com/publication/CB3tech/Peploe_et_al_2019.pdf · Repository: https://hdl.handle.net/2134/36594 · PubMed 30500770 [FT]
2. Peploe, C., McErlain-Naylor, S., Harland, A., & King, M. (2017). Relationships between hitting technique and ball carry distance in cricket. *35th ISBS Conference*, Cologne, pp. 1044–1047. https://www.stuartmcnaylor.com/publication/ISBS17/Peploe_et_al_2017.pdf [FT]
3. McErlain-Naylor, S. A., Peploe, C., Grimley, J., Deshpande, Y., Felton, P. J., & King, M. A. (2021). Comparing power hitting kinematics between skilled male and female cricket batters. *Journal of Sports Sciences, 39*(21), 2393–2400. https://doi.org/10.1080/02640414.2021.1934289 · PDF: https://oars.uos.ac.uk/1842/1/McErlain-Naylor%20et%20al.%2C%202021.pdf [FT]
4. Alway, P., Peploe, C., King, M., Wedatilake, T., Finch, J., & McErlain-Naylor, S. (2022). Elite female cricket power-hitting batting technique differs between fast and spin bowling deliveries. *ISBS Proceedings Archive, 40*(1), Art. 5. https://commons.nmu.edu/isbs/vol40/iss1/5 · PDF: https://www.stuartmcnaylor.com/publication/ISBS22cricketfemalebat/Alway_et_al_2022.pdf [FT]
5. McErlain-Naylor, S., Peploe, C., Grimley, J., Harland, A., & King, M. (2020). The effect of delivery method on cricket batting upper-body kinematics. *ISBS Proceedings Archive, 38*(1), 664–668. https://www.stuartmcnaylor.com/publication/ISBS20CrickDeliv/ISBS_2020_SMN_Cricket_Delivery.pdf [FT, partial]
6. McErlain-Naylor, S., Peploe, C., Felton, P., & King, M. (2022). Hitting for Six: Cricket Power Hitting Biomechanics. *The Sport and Exercise Scientist, 71*, 18–19. https://www.stuartmcnaylor.com/publication/cricket_BASES/McErlain-Naylor_et_al_2022.pdf [FT]
7. McErlain-Naylor, S., Peploe, C., Grimley, J., Felton, P., & King, M. (2019). Kinematic determinants of power hitting performance: a technique comparison of male and female cricketers (WCSMC abstract). https://www.stuartmcnaylor.com/publication/WCSMC/McErlain-Naylor_et_al_2019.pdf [FT]
8. Peploe, C., McErlain-Naylor, S. A., Harland, A. R., & King, M. A. (2018). The relationships between impact location and post-impact ball speed, bat torsion, and ball direction in cricket batting. *Journal of Sports Sciences, 36*(12), 1407–1414. https://doi.org/10.1080/02640414.2017.1389484 · https://www.stuartmcnaylor.com/publication/CB2IL/Peploe_et_al_2017.pdf [ABS + intro]
9. Peploe, C., McErlain-Naylor, S. A., Harland, A. R., Yeadon, M. R., & King, M. A. (2018). A curve fitting methodology to determine impact location, timing, and instantaneous post-impact ball velocity in cricket batting. *Proc IMechE Part P, 232*(3), 185–196. [cited; not read]
10. Peploe, C. (2016). *The kinematics of batting against fast bowling in cricket* (PhD thesis, Loughborough University). https://dspace.lboro.ac.uk/2134/22336 [not accessed]

### X-factor, golf and baseball
11. McLean, J. (1992). Widen the gap. *Golf Magazine*, 49–53. [SEC]
12. Cheetham, P. J., Martin, P. E., Mottram, R. E., & St Laurent, B. F. (2001). The importance of stretching the "X-Factor" in the downswing of golf: The "X-Factor Stretch". In P. R. Thomas (Ed.), *Optimising Performance in Golf* (pp. 192–199). Australian Academic Press. [SEC]
13. Myers, J., Lephart, S., Tsai, Y. S., Sell, T., Smoliga, J., & Jolly, J. (2008). The role of upper torso and pelvis rotation in driving performance during the golf swing. *J Sports Sci, 26*(2), 181–188. https://doi.org/10.1080/02640410701373543 [ABS]
14. Chu, Y., Sell, T. C., & Lephart, S. M. (2010). The relationship between biomechanical variables and driving performance during the golf swing. *J Sports Sci, 28*(11), 1251–1259. https://doi.org/10.1080/02640414.2010.507249 [ABS]
15. Zheng, N., Barrentine, S. W., Fleisig, G. S., & Andrews, J. R. (2008). Kinematic analysis of swing in pro and amateur golfers. *Int J Sports Med, 29*(6), 487–493. https://doi.org/10.1055/s-2007-989229 [ABS]
16. Kwon, Y. H., Han, K. H., Como, C., Lee, S., & Singhal, K. (2013). Validity of the X-factor computation methods and relationship between the X-factor parameters and clubhead velocity in skilled golfers. *Sports Biomech, 12*(3), 231–246. https://doi.org/10.1080/14763141.2013.771896 [ABS]
17. Brown, S. J., Selbie, W. S., & Wallace, E. S. (2013). The X-Factor: an evaluation of common methods used to analyse major inter-segment kinematics during the golf swing. *J Sports Sci, 31*(11), 1156–1163. https://doi.org/10.1080/02640414.2013.775474 [ABS]
18. Joyce, C., Burnett, A., & Ball, K. (2010). Methodological considerations for the 3D measurement of the X-factor and lower trunk movement in golf. *Sports Biomech, 9*(3), 206–221. https://doi.org/10.1080/14763141.2010.516446 [ABS]
19. Joyce, C. (2017). An examination of the correlation amongst trunk flexibility, x-factor and clubhead speed in skilled golfers. *J Sports Sci, 35*(20), 2035–2041. https://doi.org/10.1080/02640414.2016.1252052 [ABS]
20. Joyce, C. (2017). The most important "factor" in producing clubhead speed in golf. *Hum Mov Sci, 55*, 138–144. https://doi.org/10.1016/j.humov.2017.08.007 [ABS]
21. Lamb, P. F., & Pataky, T. C. (2018). The role of pelvis-thorax coupling in controlling within-golf club swing speed. *J Sports Sci, 36*(19), 2164–2171. https://doi.org/10.1080/02640414.2018.1442287 [ABS]
22. Han, K. H., Como, C., Kim, J., Hung, C. J., Hasan, M., & Kwon, Y. H. (2019). Effects of pelvis-shoulders torsional separation style on kinematic sequence in golf driving. *Sports Biomech, 18*(6), 663–685. https://doi.org/10.1080/14763141.2019.1629617 [ABS]
23. Bourgain, M., Rouch, P., Rouillon, O., Thoreux, P., & Sauret, C. (2022). Golf swing biomechanics: a systematic review and methodological recommendations for kinematics. *Sports, 10*(6), 91. https://doi.org/10.3390/sports10060091 [ABS]
24. Lephart, S. M., Smoliga, J. M., Myers, J. B., Sell, T. C., & Tsai, Y. S. (2007). An eight-week golf-specific exercise program improves physical characteristics, swing mechanics, and golf performance in recreational golfers. *J Strength Cond Res, 21*(3), 860–869. https://doi.org/10.1519/R-20606.1 [ABS]
25. Titleist Performance Institute. The difference between X-factor and X-factor stretch. https://www.mytpi.com/articles/biomechanics/the-difference-between-x-factor-and-x-factor-stretch [FT; vendor] · The Pelvic Rotation Test. https://www.mytpi.com/articles/screening/the-pelvic-rotation-test [FT]
26. Fleisig, G. S., Hsu, W. K., Fortenbaugh, D., Cordover, A., & Press, J. M. (2013). Trunk axial rotation in baseball pitching and batting. *Sports Biomech, 12*(4), 324–333. https://doi.org/10.1080/14763141.2013.838693 [ABS]
27. Welch, C. M., Banks, S. A., Cook, F. F., & Draovitch, P. (1995). Hitting a baseball: a biomechanical description. *J Orthop Sports Phys Ther, 22*(5), 193–201. https://doi.org/10.2519/jospt.1995.22.5.193 [ABS]
28. Escamilla, R. F., Fleisig, G. S., DeRenne, C., Taylor, M. K., Moorman, C. T., Imamura, R., Barakatt, E., & Andrews, J. R. (2009). A comparison of age level on baseball hitting kinematics. *J Appl Biomech, 25*(3), 210–218. https://doi.org/10.1123/jab.25.3.210 [ABS]
29. Dowling, B., & Fleisig, G. S. (2016). Kinematic comparison of baseball batting off of a tee among various competition levels. *Sports Biomech, 15*(3), 255–269. https://doi.org/10.1080/14763141.2016.1159320 [ABS]
30. Putnam, C. A. (1993). Sequential motions of body segments in striking and throwing skills. *J Biomech, 26*(Suppl 1), 125–135. https://doi.org/10.1016/0021-9290(93)90084-r [ABS]
31. Tinmark, F., Hellström, J., Halvorsen, K., & Thorstensson, A. (2010). Elite golfers' kinematic sequence in full-swing and partial-swing shots. *Sports Biomech, 9*(4), 236–244. https://doi.org/10.1080/14763141.2010.535842 [ABS]
32. Gluck, G. S., Bendo, J. A., & Spivak, J. M. (2008). The lumbar spine and low back pain in golf: a literature review of swing biomechanics and injury prevention. *Spine J, 8*(5), 778–788. https://doi.org/10.1016/j.spinee.2007.07.388 [ABS]
33. Lindsay, D., & Horton, J. (2002). Comparison of spine motion in elite golfers with and without low back pain. *J Sports Sci, 20*(8), 599–605. https://doi.org/10.1080/026404102320183158 [ABS]
34. Szymanski, D. J., et al. (2007). Effect of torso rotational strength on angular hip, angular shoulder, and linear bat velocities of high school baseball players. *J Strength Cond Res, 21*(4), 1117–1125. https://doi.org/10.1519/R-18255.1 [ABS]
35. Hardy, S. G. J., Edwards, K. M., & Freeston, J. (2025). The physical determinants of bat speed in elite female cricketers. *Int J Sports Physiol Perform, 20*(10), 1426–1433. https://doi.org/10.1123/ijspp.2025-0093 [ABS]

### Cricket batting technique (other)
36. Stretch, R., Buys, F., Du Toit, E., & Viljoen, G. (1998). Kinematics and kinetics of the drive off the front foot in cricket batting. *J Sports Sci, 16*(8), 711–720. https://doi.org/10.1080/026404198366344 [ABS]
37. Stuelcken, M. C., Portus, M. R., & Mason, B. R. (2005). Off-side front foot drives in men's high performance cricket. *Sports Biomech, 4*(1), 17–35. https://doi.org/10.1080/14763140508522849 [ABS]
38. Taliep, M. S., Galal, U., & Vaughan, C. L. (2007). The position of the head and centre of mass during the front foot off-drive in skilled and less-skilled cricket batsmen. *Sports Biomech, 6*(3), 345–360. https://doi.org/10.1080/14763140701491310 [ABS]
39. Noorbhai, H. (2020). A systematic review of the batting backlift technique in cricket. *J Hum Kinet, 75*, 207–223. https://doi.org/10.2478/hukin-2020-0026 [ABS]
40. Noorbhai, M. H., & Noakes, T. D. (2019). The lateral batting backlift technique: is it a contributing factor to success for professional cricket players at the highest level? *S Afr J Sports Med, 31*(1). https://doi.org/10.17159/2078-516X/2019/v31i1a5460 [ABS]
41. Wigmore, T. (2021, 24 Sept). How do batters train for the demands of T20? *The Cricket Monthly* (ESPNcricinfo). https://www.thecricketmonthly.com/story/1278775/how-do-batters-train-for-the-demands-of-t20 [FT]
42. Burnett, A. (2017, 19 May). Power hitting expert Julian Wood… *cricket.com.au*. https://www.cricket.com.au/news/3288589 [FT]

### Measurement / pose estimation
43. Bazarevsky, V., Grishchenko, I., et al. (2020). BlazePose: On-device real-time body pose tracking. arXiv:2006.10204. https://arxiv.org/abs/2006.10204 [SEC]
44. Grishchenko, I., Bazarevsky, V., et al. (2022). BlazePose GHUM Holistic: Real-time 3D human landmarks and pose estimation. arXiv:2206.11678. https://arxiv.org/abs/2206.11678 [FT]
45. Google AI Edge. MediaPipe Pose Landmarker documentation. https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker · Legacy Pose docs (z semantics): https://github.com/google-ai-edge/mediapipe/blob/v0.10.9/docs/solutions/pose.md [FT]
46. Ingwersen, C. K., Jensen, J. N., Hannemose, M. R., & Dahl, A. B. (2023). Evaluating current state of monocular 3D pose models for golf. *Proc. Northern Lights Deep Learning Workshop, 4*. https://doi.org/10.7557/18.6793 [FT]
47. Uhlrich, S. D., et al. (2023). OpenCap: Human movement dynamics from smartphone videos. *PLoS Comput Biol, 19*(10), e1011462. https://doi.org/10.1371/journal.pcbi.1011462 [ABS]
48. Oyama, S., Sosa, A., Campbell, R., & Correa, A. (2017). Reliability and validity of quantitative video analysis of baseball pitching motion. *J Appl Biomech, 33*(1), 64–68. https://doi.org/10.1123/jab.2016-0011 [ABS]
49. Murugan, A. S., et al. (2025). Optimising computer vision-based ergonomic assessments: sensitivity to camera position and monocular 3D pose model. *Ergonomics, 68*(1), 120–137. https://doi.org/10.1080/00140139.2024.2304578 [ABS]
50. Yue, X., Gu, Y., & Yu, B. (2026). Validation of single-camera MediaPipe BlazePose for knee joint angle measurement across multiple functional tasks. *JMIR Rehabil Assist Technol, 13*, e102399. https://doi.org/10.2196/102399 [ABS]
51. "From sparse to dense: fine-tuning 2D pose estimation models for markerless biomechanical analysis" (2026). *Comput Methods Biomech Biomed Eng: Imaging & Visualization*. https://doi.org/10.1080/21681163.2026.2727484 [UNVERIFIED: 403; search snippet only]
52. Sportsbox AI technology page (vendor). https://www.sportsbox.ai/technology [no validation data found]

### Dr Mian Muhammad Awais
53. LUMS faculty profile. https://lums.edu.pk/lums_employee/516 · SBASSE faculty list: https://soe.lums.edu.pk/sbasse-faculty/m [FT]
54. Ayub, M. S., Ullah, N., Ali, S., Khan, I. U., Awais, M. M., Khan, M. A., & Faizullah, S. (2023). CAMP: A context-aware cricket players performance metric. *Journal of the Operational Research Society, 75*(6), 1140–1156. https://doi.org/10.1080/01605682.2023.2237530 · arXiv:2307.13700 https://arxiv.org/abs/2307.13700 [ABS]
55. Kamran, M., Baig, M., Awais, M. M., El-Alfy, E.-S. M., & Akhunzada, A. (2025). PSL-CFRT: A benchmark multi-view dataset for continuous Pakistani Sign Language fingerspelling recognition and translation. *ITIKD 2025*. https://doi.org/10.1109/itikd63574.2025.11005359 [ABS via OpenAlex]
56. OpenAlex author record (LUMS). https://openalex.org/A5101946543 [FT listing]
