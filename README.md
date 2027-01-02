# Datasets that a random number generator can reproduce

Some public datasets about patients or study participants have columns that match, row for row, what a random number
generator gives from a common seed. This repo lists the ones found so far and keeps checking more.

Found with Claude Code. The lung cancer and sleep datasets were also checked with
[rngdetect](https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector) from the Metascience
Observatory, which is the broader tool for this.

A match shows how numbers can be made, not who made them or why.

## Results

This section is written by `build_readme.py` from what the runs found.

<!-- results -->

| Dataset | Matching columns | Rows | Generator |
| --- | --- | --- | --- |
| [Development, Validation and Reliability of Sleep Disability Questionnaire in Individuals with Chronic Low Back Pain: A Data Set](https://doi.org/10.17632/567km2drbn.1) | 5 of 41: age\_years, sex, height\_cm, weight\_kg, bmi\_kg\_m2 | 149 | NumPy RandomState, seed 42 |
| [A Multi-Hospital Clinical Dataset for Lung Cancer Mortality and Survival Analysis in Dhaka, Bangladesh](https://doi.org/10.17632/wzzxjs8gww.1) | 14 of 17: age, gender, hospital, cancer\_stage, family\_history, smoking\_status, bmi, cholesterol\_level, hypertension, asthma, cirrhosis, other\_cancer, treatment\_type, survived | 1,782 | NumPy RandomState, seed 42 |
| [Effect of Acute Isometric Handgrip Exercise on Working Memory Performance in Young Adults.](https://doi.org/10.17632/fvd5r5w7f8.4) | post\_heart\_rate\_bpm, systolic\_BP\_mmHg, diastolic\_BP\_mmHg | 98 | numpy RandomState normal, seed 42 |
| [Survey Data on AI Access, Training, Perceptions, Usage Intentions, and Critical-Thinking Activities among Vietnamese University Students](https://doi.org/10.17632/kt5md32wd4.1) | Year, FRQ, TRN, POL | 1,195 | numpy RandomState uniform weighted choice, seed 1234 |
| [Generative AI Tool Usage, Preferences and Trust Among College Students](https://doi.org/10.17632/n3n4wrjzvm.1) | Age\_Group, Year\_of\_Study, Field\_of\_Study, GenAI\_Usage\_Frequency | 960 | numpy default\_rng uniform weighted choice, seed 42 |
| [Entrepreneurial self-efficacy and innovation capability across experiential, AI-enabled and networked learning in entrepreneurship education](https://doi.org/10.17632/sd8n3t53x9.1) | Gender, Age\_Group, Discipline, AI\_Tool\_Usage | 300 | numpy RandomState uniform weighted choice, seed 123 |
| [Investigating the effect of vertical visual perspective on unethical consumer behavior](https://doi.org/10.6084/m9.figshare.35231917.v1) | risk\_ca, risk\_pu, reality, clarity, imaginability, gender, educa, ai\_exp, human\_likeness, risk\_caught, risk\_punish | 312 | numpy RandomState randint; numpy RandomState uniform weighted choice, seed 123 and 2024 |
| [Spiritual Leadership, Psychological Safety, AI Anxiety and Employee Adaptive Performance: A Two-Wave Survey Dataset.](https://doi.org/10.6084/m9.figshare.35509990.v1) | AGE, GEN, EDU | 195 | numpy RandomState uniform weighted choice, seed 42 |
| [Digital financial literacy and financial resilience among gastronomic entrepreneurs in the Chiclayo district, Peru](https://doi.org/10.6084/m9.figshare.33312225.v2) | dataset\_respuestas\_sin\_identificadores.csv: age\_category, dataset\_respuestas\_sin\_identificadores.csv: gender, dataset\_respuestas\_sin\_identificadores.csv: education, dataset\_respuestas\_sin\_identificadores.csv: business\_tenure, dataset\_respuestas\_sin\_identificadores.csv: formality, dataset\_respuestas\_sin\_identificadores.csv: age\_code, dataset\_respuestas\_sin\_identificadores.csv: gender\_code, dataset\_respuestas\_sin\_identificadores.csv: education\_code, dataset\_respuestas\_sin\_identificadores.csv: tenure\_code, dataset\_respuestas\_sin\_identificadores.csv: formality\_code | 179 | numpy RandomState uniform weighted choice, seed 42 |
| [Deep learning-based visual feature recognition for chronic diabetic foot ulcers: source data and analysis code](https://doi.org/10.6084/m9.figshare.34922664.v1) | Camera\_Model, Distance\_cm, BMI, SBP\_mmHg, DBP\_mmHg | 1,129 | numpy default\_rng uniform weighted choice; numpy default\_rng uniform; numpy default\_rng normal, seed 42 |
| [Dataset](https://doi.org/10.6084/m9.figshare.34295775.v1) | Age, Farm\_Size, Cooperative\_Membership, Government\_Programs | 374 | numpy RandomState randint; numpy RandomState uniform; numpy RandomState randint choice of 2, seed 42 |
| [AI evaluative judgement](https://doi.org/10.6084/m9.figshare.33512452.v1) | Q6, Q9 | 1,264 | numpy RandomState uniform weighted choice, seed 42 |
| [Uganda CBC vs Old Curriculum: Student Performance Dataset (2023-2025)](https://doi.org/10.17632/vm8v7f8ygy.1) | district, school\_type, curriculum, class\_level, exam\_year, subject, gender, teaching\_method | 500 | numpy RandomState randint choice of 6; numpy RandomState randint choice of 2; numpy RandomState randint; numpy RandomState randint choice of 7, seed 42 |
| [Instagram Political Engagement Among Indian Gen Z: Survey Dataset (Tier 1 Cities of South India)](https://doi.org/10.17632/x58khyw3tf.1) | City, Gender, Age, Household\_Income, Instagram\_Daily\_Usage | 600 | numpy RandomState uniform weighted choice; numpy RandomState normal, seed 42 |
| [AI EVALUATIVE JUDGEMENT](https://doi.org/10.17632/yrpbchvy5f.1) | Q6, Q9 | 1,264 | numpy RandomState uniform weighted choice, seed 42 |
| [Predictors of Functional Improvement after Transurethral Resection of the Prostate in Men with Detrusor Underactivity and Bladder Outlet Obstruction: A Prospective Cohort Study Dataset](https://doi.org/10.6084/m9.figshare.33399334.v1) | Age years, BMI kg m2, Symptom duration months, Postop Na mmol L, Postop K mmol L | 50 | numpy default\_rng normal, seed 9 |
| [Excel sheet Of TURP in UAB](https://doi.org/10.6084/m9.figshare.33317877.v1) | Age years, BMI kg m2, Symptom duration months, Postop Na mmol L, Postop K mmol L | 50 | numpy default\_rng normal, seed 9 |
| [DATA SET](https://doi.org/10.6084/m9.figshare.33273996.v1) | Sex, Age\_Group, Tenure, Sector, Firm\_Size, Formality | 400 | numpy RandomState uniform weighted choice, seed 42 |
| [Cognitive Assessment Questionnaire Dataset](https://doi.org/10.17632/m2b8563ks5.1) | Distractibility\_Category, False\_Triggering\_Category | 1,399 | numpy RandomState randint choice of 3; numpy RandomState randint choice of 2, seed 42 |
| [Survey Data on Household Waste Segregation Awareness, Practices, and Challenges in Bangladesh](https://doi.org/10.17632/nn97jtx4xd.1) | Q1\_Familiar, Q2\_Currently\_Separate, Q4\_More\_Likely\_If\_Bins, Q5\_Biggest\_Challenge, Q6\_Bins\_Help\_Identify | 80 | numpy RandomState uniform weighted choice, seed 42 |
| [From Emotion to Error: How Physiological Arousal Drives Emergency Decision Failure in Virtual Mining](https://doi.org/10.17632/f5v4b473r3.1) | E, M, SPB\_peace, DPB\_peace, HR\_peace, SC\_peace | 1,000 | numpy RandomState uniform weighted choice; numpy RandomState normal, seed 123 and 42 |
| [Dataset and Source Code for "Laplace-Domain Boundary Integral Analysis of Fractional Dual-Phase-Lag Bioheat Transfer in Layered Retinal Media"](https://doi.org/10.6084/m9.figshare.33113543.v2) | retinal\_fdpl\_bem\_repository\_package\_v1.0.0/data/figure\_data/Fig21\_cohort.csv: power\_w, retinal\_fdpl\_bem\_repository\_package\_v1.0.0/data/figure\_data/Fig21\_cohort.csv: relative\_absorption, retinal\_fdpl\_bem\_repository\_package\_v1.0.0/data/figure\_data/Fig21\_cohort.csv: alpha, retinal\_fdpl\_bem\_repository\_package\_v1.0.0/data/figure\_data/Fig21\_cohort.csv: tau\_eff\_s, retinal\_fdpl\_bem\_repository\_package\_v1.0.0/data/figure\_data/Fig21\_cohort.csv: perfusion\_s\_inv | 200 | numpy default\_rng uniform, seed 2026 |
| [Study2 survey experiment data](https://doi.org/10.6084/m9.figshare.33066311.v1) | CV1, CV2, CV3, CV4, CV5 | 628 | numpy RandomState uniform weighted choice, seed 42 |
| [Thromboelastography-Guided Coagulation Monitoring in Multiple Myeloma: A Prospective Cohort Study](https://doi.org/10.6084/m9.figshare.33027311.v1) | Disease characteristics, Unnamed: 10 | 202 | numpy RandomState uniform weighted choice, seed 42 |
| [Gen Z SMM Purchase Intention Survey](https://doi.org/10.6084/m9.figshare.32944586.v1) | Gender, Monthly\_Income\_RM, University\_Type, Online\_Shopping\_Frequency, Primary\_Platform | 330 | numpy RandomState uniform weighted choice, seed 42 |
| [Dataset for: The Sequencing of AI Engagement: Prompt-First AI Use, Reflection, and Perceived Originality Among Indian Professionals](https://doi.org/10.17632/24vbctszpz.1) | Eligibility\_AI\_use\_status, AI\_use\_frequency, Age\_band, Gender, Highest\_education\_completed, Job\_seniority\_level, Primary\_work\_function, Industry\_sector, Organization\_type, City\_classification | 549 | numpy RandomState uniform weighted choice, seed 123 and 42 |
| [Effects of a Sound-Based Meditative Intervention on Anxiety, Depression, Salivary Cortisol Levels, and Blood Pressure: A Randomized Controlled Trial](https://doi.org/10.17632/ts5sbcxgv9.3) | Pre\_HADS\_Anxiety, Pre\_HADS\_Depression, Pre\_Cortisol\_Level, Pre\_Blood\_Pressure | 100 | numpy RandomState normal, seed 42 |
| [Multi-Pillar Construction Supervision and Sustainability Performance Dataset (PLS-SEM)](https://doi.org/10.17632/vxwjgj6ffx.2) | Respondent\_Category, Professional\_Experience, Project\_Type, DEF\_Lack\_Formal\_Sustainability\_Training, DEF\_Limited\_Knowledge\_Env\_Compliance, DEF\_Inadequate\_Safety\_Management\_Skills, DEF\_Limited\_BIM\_Digital\_Knowledge, DEF\_Shortage\_of\_Certified\_Supervisors | 597 | numpy RandomState uniform weighted choice, seed 42 |
| [Ghana AI Innovation Readiness Dataset](https://doi.org/10.17632/fc669t4kft.1) | Sector, FirmSize, Region, DigitalAdoptionLevel, YearsInOperation | 412 | numpy RandomState uniform weighted choice; numpy RandomState randint, seed 42 |
| [Enhancing the Objective Identification of Depression Risk in University Students via a Hybrid Intelligent Multimodal Assessment Model](https://doi.org/10.6084/m9.figshare.30050239.v5) | age, gender, family\_economic\_status | 3,000 | python random randint; numpy RandomState uniform weighted choice, seed 42 |
| [Data-driven cultural innovation of Dong cultural heritage: household air conditioner design features and cultural-emotional ratings](https://doi.org/10.6084/m9.figshare.32604486.v1) | date/design\_data.xlsx Sheet1: G1, date/design\_data.xlsx Sheet1: G2, date/design\_data.xlsx Sheet1: G3, date/design\_data.xlsx Sheet1: G4, date/design\_data.xlsx Sheet1: G5, date/design\_data.xlsx Sheet1: G6, date/design\_data.xlsx Sheet1: G7, date/design\_data.xlsx Sheet1: G8, date/design\_data.xlsx Sheet1: G9, date/design\_data.xlsx Sheet1: G10 | 800 | numpy RandomState randint, seed 42 |
| [Effects of an AR-Enhanced Gamified Heritage Trail on Heritage Knowledge and Historical Attitudes: A Quasi-Experimental Study in Eastern Hebei, China](https://doi.org/10.6084/m9.figshare.32595996.v1) | Unnamed: 5, Unnamed: 15 | 1,201 | numpy default\_rng normal, seed 42 |
| [De-identified dataset for: Associations between Physical Fitness and Mental Health in Chinese Preschoolers – The Mediating Role of Physical Self-Concept (N=320)](https://doi.org/10.6084/m9.figshare.32266776.v1) | Kindergarten, Sex, Age\_yr, Father\_Edu, Mother\_Edu, Family\_Income, Only\_Child | 320 | numpy RandomState uniform weighted choice; numpy RandomState uniform, seed 2024 |
| [Dataset](https://doi.org/10.6084/m9.figshare.32231913.v1) | Age, Gender, Diabetes\_Duration | 328 | numpy RandomState normal; numpy RandomState uniform weighted choice, seed 42 |
| [The Rise of Sleep Tourism: Investigating Generation Z’s Willingness to Pay a Premium for Sleep-Optimized Accommodations.](https://doi.org/10.6084/m9.figshare.32229783.v1) | Gender, Age\_Group, Education, Occupation, Monthly\_Income, Travel\_Frequency | 224 | numpy RandomState uniform weighted choice, seed 42 |
| [Integrated Accounting and Macroeconomic Analysis of Bangladesh's Sacrifice Economy: Market Structure, Financial Flow, and Welfare Effects](https://doi.org/10.17632/5hmvhpyh5v.1) | division, urban\_rural, performed\_qurbani\_2024, share\_in\_collective, purchase\_channel, financing\_source, satisfaction\_score\_1\_5, price\_perception\_1\_5, welfare\_score\_1\_5 | 620 | numpy RandomState uniform weighted choice, seed 42 |
| [Learning Culture That Delivers Sustainable Innovation Performance: The Hidden Pathway of Sharing and Absorption](https://doi.org/10.17632/rvhh2rdt7t.2) | Gender, Age Group, Industry | 240 | numpy RandomState uniform weighted choice, seed 42 |
| [Algorithmic Power, Visibility-Based Credibility, and Audience Engagement with Cause-Related Content: An Audience-Side Test of Platform-Mediated Communication](https://doi.org/10.17632/wvmkzy7ys4.1) | P1\_Platform, P2\_Frequency, D1\_Age, D2\_Gender, D3\_Country | 580 | numpy RandomState uniform weighted choice; numpy RandomState randint choice of 5; numpy RandomState randint choice of 3, seed 42 |
| [The Effectiveness of the Electronic Voucher System in Promoting Agricultural Development Among Small-Scale Farmers in Chongwe District, Zambia](https://doi.org/10.17632/fcrf98n57y.1) | E-Voucher\_Dataset\_Package/Dataset/e\_voucher\_effectiveness\_dataset (2).csv: Crop\_Diversification\_Level, E-Voucher\_Dataset\_Package/Dataset/e\_voucher\_effectiveness\_dataset (2).csv: Climate\_Resilience\_Practices, E-Voucher\_Dataset\_Package/Dataset/e\_voucher\_effectiveness\_dataset (2).csv: Extension\_Service\_Access, E-Voucher\_Dataset\_Package/Dataset/e\_voucher\_effectiveness\_dataset (2).csv: Digital\_Literacy\_Level, E-Voucher\_Dataset\_Package/Dataset/e\_voucher\_effectiveness\_dataset (2).csv: Market\_Access | 96 | numpy RandomState randint; numpy RandomState randint choice of 2, seed 42 |
| [Artificial Intelligence Music Platform for Piano Majors Improves Learning and Reduces Anxiety:2Randomized Study with Heart Rate Variability Cues](https://doi.org/10.6084/m9.figshare.32052513.v1) | age, years\_of\_piano\_study, weekly\_practice\_hours, pre\_total, pre\_time\_min, post\_time\_min | 40 | numpy default\_rng integers; numpy default\_rng uniform; numpy default\_rng normal, seed 42 |
| [CP, motor and growth](https://doi.org/10.6084/m9.figshare.31939917.v1) | Botulinum toxin history, Therapy frequency per week, Gestational age, Feeding difficulty yes/no, Seizure disorder yes/no, Visual impairment yes/no | 107 | numpy RandomState uniform weighted choice; numpy RandomState randint; numpy RandomState normal, seed 42 |
| [Protocol for Proximal Femoral Nail Antirotation After Antiplatelet Discontinuation in Elderly Intertrochanteric Fractures](https://doi.org/10.6084/m9.figshare.31851535.v1) | Age, Sex, BMI, AO\_Type, Platelet | 114 | numpy RandomState normal; numpy RandomState uniform weighted choice, seed 42 |
| [Demographic Profile of HR Professionals in Multinational Organisations (Pakistan)](https://doi.org/10.6084/m9.figshare.31848271.v1) | Sector, Experience\_Years, Position\_Level | 312 | numpy RandomState randint choice of 4; numpy RandomState randint; numpy RandomState randint choice of 3, seed 42 |
| [Denosumab Demonstrates Superior Bone Mineral Density Gains Compared to Zoledronic Acid in Primary Osteoporosis: A 36-Month Retrospective Analysis — the raw data of this study](https://doi.org/10.6084/m9.figshare.31834045.v1) | BMI（kg/m²）, Ca(mmol/L） | 215 | numpy RandomState normal, seed 88 and 42 |
| [Digital Capability and Green Innovation as Drivers of Sustainable SME Performance](https://doi.org/10.17632/rbwyfhvb9k.1) | Sector, Firm Age, Employees, Revenue Level, Digital Maturity, Market Scope | 200 | numpy RandomState uniform weighted choice, seed 42 |
| [Dataset\_Differences in the Intended Use of Artificial Intelligence between Students and Faculty in Higher Education: An Empirical Analysis](https://doi.org/10.6084/m9.figshare.31282147.v1) | Gender, Discipline | 450 | numpy RandomState uniform weighted choice, seed 42 |
| [Sustainability Assessment of Festival Events](https://doi.org/10.6084/m9.figshare.31223821.v1) | Gender, Age, Education, Prior\_Experience, Travel\_Distance | 500 | numpy RandomState uniform weighted choice, seed 42 |
| [Data for: The impact of operations planning on organizational performance](https://doi.org/10.6084/m9.figshare.31136410.v1) | Gender, Age, Work Experience, Unnamed: 0, Unnamed: 1, Unnamed: 3 | 404 | numpy RandomState uniform weighted choice, seed 42 |
| [Explainable AI-Driven Recommendation Systems](https://doi.org/10.17632/bprz9r8f8v.1) | Gender, Age, Frequency, Education | 99 | numpy RandomState randint choice of 2; numpy RandomState randint, seed 42 |
| [Timing and Surgical Strategies for Reconstruction of Iatrogenic Bile Duct Injury Following Cholecystectomy: A Retrospective Cohort Study](https://doi.org/10.17632/w3gzsytfsb.2) | Strasberg\_Classification, Diagnosis\_Timing | 54 | numpy RandomState uniform weighted choice, seed 42 |
| [Neurodiversity in Educational Settings: Anonymized Trait-Level Dataset of Neurodivergent Cognitive and Behavioral Profiles (Ages 10–18)](https://doi.org/10.17632/22mw357f2y.1) | age, gender, education\_level, social\_communication, sensory\_processing, attention\_regulation, executive\_functioning, emotional\_regulation, cognitive\_flexibility, routine\_adherence, social\_anxiety, empathy\_expression, motor\_coordination, transition\_difficulty, special\_interests | 420 | numpy RandomState randint; numpy RandomState uniform weighted choice, seed 123 |
| [survey\_data](https://doi.org/10.6084/m9.figshare.31081351.v1) | Age, Gender, Experience, IMP, SAcc, StAcc, IRR, DIAG, IMPR, EXAM, EQUIV, IGN | 150 | numpy RandomState uniform weighted choice; numpy RandomState normal, seed 42 |
| [New Human Resource Management Constructs for Generative AI Skills](https://doi.org/10.6084/m9.figshare.31064758.v1) | COUNTRY, AGE, GENDER, EDUCATION, SECTOR | 420 | numpy RandomState uniform weighted choice; numpy RandomState randint choice of 3, seed 123 |
| [COPD Predictors HDU](https://doi.org/10.6084/m9.figshare.31022101.v2) | Age, Ethnicity, Residence, Severity of COPD, History of Prior COPD Admission, Duration of COPD (years), Comorbidities, Length of Stay HDU (days), COPD Severity Grouped | 200 | numpy RandomState randint; numpy RandomState randint choice of 5; numpy RandomState uniform weighted choice; numpy RandomState randint choice of 6, seed 42 |
| [Goziiri community data](https://doi.org/10.6084/m9.figshare.31017151.v1) | Leader\_Influence, Migration\_Exposure, Comm\_Elders, Comm\_Radio, Comm\_NGO | 160 | numpy RandomState uniform weighted choice, seed 42 |
| [EEG and fMRI signals during REM Sleep](https://doi.org/10.6084/m9.figshare.30995047.v1) | delta\_power, theta\_power, alpha\_power | 10,000 | numpy RandomState uniform, seed 42 |
| [Multimodal Pelvic Floor Rehabilitation in Chronic Stroke Survivors: Long-Term Efficacy, Optimal Protocols, and Adjunctive Therapies for Comprehensive Pelvic Floor Dysfunction – A Multicenter Random](https://doi.org/10.6084/m9.figshare.30983716.v2) | Baseline\_Oxford, Age, MonthsSinceStroke | 420 | python random gauss, seed 123 |
| [Targeted Ankle Proprioceptive Training Improves Balance, Gait, and Functional Mobility in Chronic Stroke Survivors: A Multicenter Randomized Controlled Trial with Longitudinal Follow-Up](https://doi.org/10.6084/m9.figshare.30983485.v3) | Acute\_Aff, Subacute\_Aff, Chronic\_Aff, Acute\_Unaff, Subacute\_Unaff, Chronic\_Unaff | 42 | numpy RandomState normal, seed 123 |
| [Executive Function and Sensory Processing in ASD and Epilepsy](https://doi.org/10.17632/s9n5h4xjzd.1) | Sexo, Edad, Tiempo tratamiento, Grado discapacidad, Apoyo escolar, Estado neonatal, Medicación | 150 | numpy RandomState uniform weighted choice; numpy RandomState randint choice of 3; numpy RandomState randint choice of 4, seed 42 |
| [Differential Effects of Multidimensional Perfectionism on Burnout and Loneliness Among Delhi NCR Corporate Employees: A Path Analysis](https://doi.org/10.6084/m9.figshare.30674240.v2) | Rigid Perfectionism, Narcissistic Perfectionism, Self Critical Perfectionism | 875 | numpy RandomState randint, seed 42 |
| [Distribution of Traditional Chinese Medicine Pattern Elements in Patients with Gastric Cancer: A Cross-Sectional Study](https://doi.org/10.6084/m9.figshare.30405196.v2) | Age Group, Disease Location | 60 | python random randint choice of 5; python random randint choice of 7, seed 42 |
| [A Clinical Protocol for Integrating Wenyang Tongluo Detoxification Formula with Immunotherapy and Targeted Therapy in Advanced Gastric Cancer Patients](https://doi.org/10.6084/m9.figshare.30465338.v2) | Abdominal Pain (Before Treatment), Abdominal Pain (After Treatment), KPS (Before Treatment), KPS (After Treatment), CD8+ T Cells (Before Treatment), CD8+ T Cells (After Treatment) | 60 | numpy RandomState uniform; numpy RandomState randint, seed 42 |
| [Randomized Trial of Huangdi Neijing Three-Talents Acupuncture plus NSAIDs for Primary Dysmenorrhea (Deficiency-Cold Pattern)](https://doi.org/10.6084/m9.figshare.30416203.v1) | Age, VAS Score (Pre-Treatment), VAS Score (Post-Treatment), TCM Syndrome Score (Pre-Treatment), TCM Syndrome Score (Post-Treatment), PGF2α (pg/mL) (Pre-Treatment), PGE2 (pg/mL) (Pre-Treatment), PGE2 (pg/mL) (Post-Treatment) | 240 | python random randint, seed 42 |
| [Multidimensional influence mechanism of college students' sports activities and happiness](https://doi.org/10.17632/cdjfm2gn97.1) | Physical\_Activity\_MET, Age, Gender, Sleep\_Duration\_Hours | 621 | numpy RandomState normal; numpy RandomState randint; numpy RandomState randint choice of 2, seed 42 |
| [Analysis code and derived data for: A Bifidobacterium-rich gut microbiome in Kenyan adults with gastric cancer and gastritis](https://doi.org/10.5281/zenodo.25240666) | m2\_analysis/05\_strain\_rerun/groups.tsv: diagnosis, m2\_analysis/03\_derived\_tables/D\_pcoa\_ko.tsv: disease, m2\_analysis/03\_derived\_tables/D\_pcoa\_taxa.tsv: disease, m2\_analysis/03\_derived\_tables/D\_alpha.tsv: disease | 200 | python random randint choice of 2, seed 42 |
| [Data and code for: Factors Influencing Public Acceptance and Investor Confidence in Renewable Energy Projects in Saudi Arabia](https://doi.org/10.5281/zenodo.25232474) | Benlaria\_RE\_Saudi\_data\_code/data/DATA.csv: Role, Benlaria\_RE\_Saudi\_data\_code/data/DATA.xlsx Sheet1: Role | 318 | numpy RandomState uniform weighted choice, seed 42 |

[A Multi-Hospital Clinical Dataset for Lung Cancer Mortality and Survival Analysis in Dhaka, Bangladesh](https://doi.org/10.17632/wzzxjs8gww.1): A PLOS One paper analyzes the file as real patient records. ([source](https://doi.org/10.1371/journal.pone.0359406))

21,160 datasets and 2,621,717 columns scanned as of 2027-01-02; 2,747 of the datasets could not be checked in full. 44 more had a hit that did not pass the checks below (every hit is in hits.csv).

<!-- /results -->

## Run

    pip install -r requirements.txt
    python repro_lung.py
    python repro_sleep.py
    python scan.py --site zenodo --datasets 10
    python build_readme.py
    python -m unittest

Each repro script downloads its dataset and rebuilds it. You can also pass the path to a copy you already have.

`lung_cancer_data.ipynb` works out the lung cancer draws from the file itself, with charts. Download the CSV from the
dataset page into this folder first, then `pip install jupyter matplotlib` and run all cells.

## The scan

`scan.py` lists datasets in [Mendeley Data](https://data.mendeley.com), [Zenodo](https://zenodo.org) and
[Figshare](https://figshare.com) whose description mentions patients, participants, students, surveys or the like, newest first, and works back through older
ones. It reads CSV, text, Excel, SPSS, Stata, SAS and R files, and zips of those. It writes `checked.csv` and `hits.csv`.

Once a day `notify.py` opens an issue listing any new matches and mentions the repository owner. `sent.txt` holds
the ones already sent.

A hit needs at least 40 rows, 98% of them equal to the generator's output after rounding, and enough distinct values
that luck is not a workable explanation. High correlation alone doesn't count.

Each hit is checked as soon as it is found, and the result goes in the `review` column of `hits.csv`. It passes when
every row of the column matches, at least two columns of the same file do, and neither the title, the description nor a
readme or codebook text file says the data is synthetic, simulated, dummy or randomly generated. Columns a study would
randomise on purpose, such as group or order, don't count. This page names a dataset from the scan only when a hit
passed. Those checks are all code. `python scan.py --recheck` downloads every dataset found so far, including the two with their
own scripts, and checks it again.

It tries common seeds in NumPy and Python's `random`, so no hit doesn't mean a dataset is real. It sends one request at
a time to each site, and stops with an error if a site refuses.
