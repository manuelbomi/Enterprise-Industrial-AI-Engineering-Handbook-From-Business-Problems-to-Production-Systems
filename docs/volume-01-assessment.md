# Volume 01 self-assessment — five real-world decisions

Complete the questions before reading the worked answers.

1. A line averages 20.00 mm with sigma 0.06 mm. The specification is 19.80–20.20 mm, and the process appears stable. What are Cp and Cpk? What assumptions are missing?
2. An inspection gauge is highly repeatable for one operator but operators disagree. What study identifies the problem, and why does this matter before training an ML model?
3. A randomized process trial finds a 0.8 percentage-point scrap reduction (95% CI 0.1 to 1.5 points). What does the interval tell you, and what additional business information is needed?
4. A pump has run for 4000 hours without failure at the end of observation. Should you mark its lifetime as 4000 hours, as an infinite lifetime, or as censored? Why?
5. A sensor's vibration has components at 30 and 60 Hz. Why might the second harmonic be interesting, and why is a peak not enough to declare bearing failure?

## Worked answers
1. Cp = (20.20-19.80)/(6×0.06)=1.111; Cpk = min(20.20-20.00,20.00-19.80)/(3×0.06)=1.111. Investigate stability, sampling independence, measurement error, distribution and which sigma estimate is being used.
2. A crossed gauge R&R study with multiple operators, parts and repeats. If operator bias is large, label quality and process variation are confounded.
3. Under the design and assumptions, the procedure estimates a positive reduction. Convert 0.8% to annual avoided defective units, margin per unit, intervention cost and a defensible causal counterfactual; check practical significance and confirm operational generalization.
4. Right-censored at 4000 hours: we know its failure time exceeds the observation window. Treating it as a failure biases reliability down; treating it as immortal biases it up.
5. Harmonics can reflect load and mechanical periodicity, but frequency and amplitude depend on RPM, sampling, mounting, resonance and operating conditions. Corroborate with physics, trends, more sensors and engineering inspection.

**Senior-level extension:** Propose a multi-site blocked randomized experiment with acceptance criteria, rollback triggers, cost sensitivity and data protection.
