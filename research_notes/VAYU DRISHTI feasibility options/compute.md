# Compute options and CPU feasibility for VAYU-DRISHTI (student team, Maharashtra, laptops only)

Research date: 18 Dec 2026. Official pages were read on this date unless marked otherwise. Free-tier terms change often, so check them again before relying on them.

Pipeline assumed: (1) download ensemble forecasts cropped to Maharashtra (~35 MB/run); (2) compute the Extreme Forecast Index (EFI) against a model climate (~7-8 GB); (3) track rain systems with TempestExtremes (C++); (4) optional small U-Net rainfall downscaler (12 km to ~5 km) with a conservation constraint; (5) Streamlit dashboard.

---

## Q1. Free GPU/CPU notebooks: Kaggle, Colab free, Lightning AI, Paperspace, SageMaker Studio Lab

### Takeaway
Kaggle is the strongest free option. It gives 30 GB RAM CPU sessions, a 12-hour session limit, 20 GB of saved output and a weekly GPU quota of about 30 hours. SageMaker Studio Lab is a fair backup with 16 GB RAM, 15 GB persistent storage and a daily cap of 4 GPU-hours. Colab free does not publish its limits and they change, so it cannot be planned around. The Lightning AI figures come only from aggregator sites. Paperspace was not checked.

### Cited Findings
**Kaggle**
- Weekly GPU quota: "The quota resets weekly and is 30 hours or sometimes higher depending on demand and resources." — [Kaggle Docs: Efficient GPU Usage](https://www.kaggle.com/docs/efficient-gpu-usage)
- Per session: 12 hours of run time for CPU and GPU notebooks (9 hours for TPU), 20 GB of auto-saved disk in /kaggle/working, plus scratch disk that is not kept after the session. — [Kaggle Docs: Notebooks](https://www.kaggle.com/docs/notebooks)
- Hardware: CPU sessions get 4 cores and 30 GB RAM. P100 GPU sessions get 1 P100, 4 cores and 29 GB RAM. T4 x2 sessions get 2 T4s, 4 cores and 29 GB RAM. TPU sessions get 96 cores and 330 GB RAM. — [Kaggle Docs: Notebooks](https://www.kaggle.com/docs/notebooks)
- Free GPU supply is limited, and "in busy times, you might be placed in a queue." — [Kaggle Docs: Notebooks](https://www.kaggle.com/docs/notebooks). One user reported waiting at queue position 2483 in 2026. This is anecdotal. — [Reddit r/kaggle](https://www.reddit.com/r/kaggle/comments/1yj5pms/how_is_the_gpu_queue_now_for_you_guys/)
- Idle timeout: the Notebooks doc gives 20 minutes of idle time for an interactive session ([Kaggle Docs: Notebooks](https://www.kaggle.com/docs/notebooks)). The GPU-tips page says interactive sessions stay active "until they reach the 60 minute idle timeout limit" ([Kaggle Docs: Efficient GPU Usage](https://www.kaggle.com/docs/efficient-gpu-usage)). **The two official pages conflict.**
- Long jobs: "Save & Run All" (commit) runs the notebook top to bottom in a separate session and must finish within 12 hours. Notebooks can also be scheduled. — [Kaggle Docs: Notebooks](https://www.kaggle.com/docs/notebooks)
- Internet: new notebooks have Internet enabled by default in the Settings pane, so a notebook can download forecast data itself. — [Kaggle Docs: Notebooks](https://www.kaggle.com/docs/notebooks)
- GPUs do not speed up pandas or scikit-learn. They help only for deep-learning frameworks. — [Kaggle Docs: Efficient GPU Usage](https://www.kaggle.com/docs/efficient-gpu-usage)
- A notebook's output (up to 20 GB) can be attached as an input to other notebooks. — [Kaggle Docs: Notebooks](https://www.kaggle.com/docs/notebooks)

**Google Colab (free tier)**
- Colab does not publish its limits. Overall usage limits, idle timeouts, maximum VM lifetime and the GPU types offered "vary over time." — [Colab FAQ](https://research.google.com/colaboratory/faq.html)
- On the free tier, notebooks run for at most 12 hours, "depending on availability and your usage patterns." Free-tier access to GPUs is "heavily restricted." Free users get a "standard system memory profile." — [Colab FAQ](https://research.google.com/colaboratory/faq.html)
- Colab gives priority to users who are actively programming. Runtimes time out when idle. — [Colab FAQ](https://research.google.com/colaboratory/faq.html)
- Eligible paid Google AI plans now include premium Colab benefits: a monthly allotment of compute units, stronger GPUs and TPUs, and background execution on higher plans. — [Colab FAQ](https://research.google.com/colaboratory/faq.html)
- Google ran an offer of one year of Google AI Pro free for students in India aged 18+. One blog gives a verification deadline of 31 Jan 2026. These are secondary sources, and the current status of the offer is unconfirmed. — [superwebtricks](https://www.superwebtricks.com/google-gemini-student-offer/), [Reddit r/GoogleGeminiAI](https://www.reddit.com/r/GoogleGeminiAI/comments/1m3a0uj/google_ai_pro_plan_now_free_for_students_in_india/)
- Kaggle runs an experimental promotion that gives Colab Pro and Pro+ subscribers 15 or 30 extra Kaggle GPU hours per week once the accounts are linked. — [Kaggle Docs: Notebooks](https://www.kaggle.com/docs/notebooks)

**Amazon SageMaker Studio Lab**
- Free, and no AWS account or credit card is needed (sign-up is by email). New accounts go on a waiting list and are usually approved within 1 to 5 business days. A mobile phone number is required to start a runtime, and each number can be used for only one account. — [Studio Lab FAQ](https://studiolab.sagemaker.aws/faq)
- One project with 15 GB of persistent storage and 16 GB RAM. CPU runtime runs on T3.xlarge and GPU runtime on G4dn.xlarge (T4). — [Studio Lab FAQ](https://studiolab.sagemaker.aws/faq)
- Limits: CPU sessions last up to 4 hours, with at most 8 hours in any 24 hours. GPU sessions last up to 4 hours, with at most 4 hours in any 24 hours. Availability is not guaranteed. Studio Lab is for learning and experimentation, not production use. — [Studio Lab FAQ](https://studiolab.sagemaker.aws/faq)

**Lightning AI** (secondary sources only)
- An aggregator lists the free tier as 15 monthly Lightning credits, 1 active Studio, 4-hour restarts, single-GPU Studios (T4/L4/A10G/L40S), 32-core CPU Studios and 50 GB of persistent storage. — [toolify.ai listing](https://www.toolify.ai/tool/lightning-ai). Another review site lists the free tier as "1 CPU core." — [aichief.com](https://aichief.com/ai-development-tools/lightning-ai/). **The two sources conflict, and neither is official.**

### Inferences
- Kaggle's 30 GB CPU sessions fit the EFI step well. The 7-8 GB model climate can be loaded, or processed in chunks with xarray/dask, inside one session. The team can upload the model climate once as a private Kaggle Dataset, or produce it once as notebook output, and reuse it.
- For a small U-Net, about 30 Kaggle GPU-hours per week is far more than needed. One P100/T4 session should finish training in well under an hour (see Q5).
- Colab free is fine for quick demos but should not be relied on for scheduled or long runs, because its limits are unpublished and change.
- Plan to work around Kaggle's GPU queue. Train during off-peak hours, or fall back to laptop CPU training (feasible, see Q5).

### Gaps
- **Paperspace (DigitalOcean) Gradient free tier:** no 2026 terms were checked. Status is unknown.
- **Lightning AI:** the official pricing page was not checked, and the aggregator figures conflict.
- **Kaggle:** the Dataset size limit (needed for uploading the ~7-8 GB model climate) was not checked. The idle-timeout figure conflicts between the two official pages.
- **Colab free:** no official numbers exist for RAM, disk or GPU hours. Google says it does not publish them.

---

## Q2. Indian government and academic compute: IndiaAI compute portal, PARAM / National Supercomputing Mission, AICTE/MeitY

### Takeaway
The IndiaAI compute portal lists "Students" as an eligible group, but it is **subsidised, not free**. The user pays the cloud provider the balance after the subsidy. Requests follow a monthly cycle (submit between the 1st and 25th, approved list published on the 10th of the next month), which is probably too slow for a hackathon. The official portal does not show a per-hour rate. Secondary reports put the average at about Rs 65 per GPU-hour; the Rs 67 figure in the brief was not found. NSM/PARAM gives free "external user" credit worth Rs 1 lakh for 6 months, but a faculty PI has to apply with a proposal.

### Cited Findings
**IndiaAI Compute Portal**
- Eligible groups listed: Researchers & Academia (h-index ≥5, or a publication in a journal with impact factor >2.5, or 150+ citations); Startups & MSMEs (DPIIT recognition, AI/ML experience, annual revenue of Rs 50 lakh or funding of Rs 100 lakh); IndiaAI Fellowship students; **Students ("Projects in AI/ML", "Aligned Academic profile")**; Early Stage Startups (4 years of AI/ML experience plus a letter from the IndiaAI CEO or a Joint Secretary-rank officer); Early Stage Researchers; Government entities. — [IndiaAI Compute Portal](https://compute.indiaai.gov.in/), [Eligibility criteria](https://compute.indiaai.gov.in/eligibilitycriteria)
- Process: log in with Meri Pehchaan (DigiLocker, e-Pramaan or Jan Parichay), complete registration with documents, get verified, then submit a project proposal "including technical approach, envisioned impact, and estimated bill of materials." Requests under 5000 GPU-hours are auto-approved. Larger requests go to the PMEC committee. "Requests should be submitted between 1-25th of the month," and PMEC publishes the approved list on the 10th of the next month. Approvals are valid for 30 days. — [IndiaAI Compute Portal FAQ](https://compute.indiaai.gov.in/)
- Payment: "IndiaAI subsidizes approved projects, but users must bear additional costs beyond the subsidy. Payments are made to the service provider as per their billing cycle." — [IndiaAI Compute Portal FAQ](https://compute.indiaai.gov.in/)
- The portal showed "414 End Users" on the page read on 18 Dec 2026. Fourteen empanelled providers are listed, including E2E, Yotta, Tata Communications, Sify, NxtGen, Neysa, CMS, Cyfuture and Locuz. — [IndiaAI Compute Portal](https://compute.indiaai.gov.in/)
- IndiaAI's own hub page says eligible users can get AI compute "at up to 40% reduced cost." — [IndiaAI Compute Capacity](https://indiaai.gov.in/hub/indiaai-compute-capacity)
- Reported rates (secondary or social sources): "₹65/hour (avg)" across 38,231 GPUs from 14 providers ([NIC India Facebook post](https://www.facebook.com/NICIndia/posts/unlock-the-power-of-ai-with-the-indiaai-compute-portalthe-portal-enables-eligibl/1366519432186452/)); "average rate … about Rs 65 per GPU per hour" ([investmentguruindia](https://investmentguruindia.com/newsdetail/indiaai-mission-34-381-gpus-onboarded-from-14-empanelled-service-providers542393)); "rate ₹65 per GPU-hour se shuru" with colleges and students able to apply ([Instagram post](https://www.instagram.com/p/DgH9W3hE4-e/)). One Reddit thread mentions an H100 "₹91.80/hr max" and doubts whether the headline rate is the rate users actually get ([Reddit r/indianstartups](https://www.reddit.com/r/indianstartups/comments/1y8a0oq/has_anyone_here_actually_got_indiaai_h100_access/)).
- Scale (secondary): 45,000+ GPUs by June 2026, and 237 projects given subsidised compute totalling 93.18 lakh GPU-hours by Aug 2026. — [LinkedIn article](https://www.linkedin.com/pulse/how-startups-can-access-indias-subsidized-ai-compute-under-tz0oc)

**National Supercomputing Mission (PARAM systems)**
- Resource share at NSM host institutes: 60% for the host institution's internal users, 20% for NSM applications, and 20% for **external users (nearby institutions and MSMEs)**. External users apply to C-DAC (nsmsupport@cdac.in) with a signed access form and a detailed project proposal justifying the need for HPC. — [NSM SoP for Resource Allocation (PDF, v1.0 dated 13 Nov 2021, uploaded 2025)](https://nsmindia.in/wp-content/uploads/2025/07/NSM-SoP-AllocationAndAccount_latest.pdf)
- Free external users get "a fixed Rs. 1 lacs compute power credit to be used for the first 6 months," at normal priority. Renewal depends on research output, and half-yearly reports are mandatory. — [NSM SoP](https://nsmindia.in/wp-content/uploads/2025/07/NSM-SoP-AllocationAndAccount_latest.pdf)
- A free-access request needs a **PI** declaration that no funds are available, a 1 to 1.5 page proposal, a statement of the PI's competence, the PI's CV and a usage estimate. A committee reviews requests about monthly. — [NSM SoP](https://nsmindia.in/wp-content/uploads/2025/07/NSM-SoP-AllocationAndAccount_latest.pdf)
- PARAM Siddhi-AI (A100 GPUs) at the National PARAM Supercomputing Facility (NPSF), C-DAC Pune, uses a Technical Affiliation Scheme. The time split is NSM projects 40%, Government/Academia 30%, Startups 20%, Industry 10%. Requests go through npsfhelp@cdac.in and take about 10 working days to process. — [NSM SoP](https://nsmindia.in/wp-content/uploads/2025/07/NSM-SoP-AllocationAndAccount_latest.pdf)
- NSM has an "Access to PARAM Systems" page with an online form. — [nsmindia.in](https://nsmindia.in/access-to-param-systems/)

### Inferences
- For a hackathon prototype, **neither IndiaAI nor NSM is practical as the main compute route.** IndiaAI is paid after subsidy, needs DigiLocker-based verification and takes up to about 6 weeks (submit by the 25th, approval on the 10th of the next month). NSM needs a faculty PI and a proposal. Mentioning them in the pitch as a scale-up path (for example, "nationwide rollout on IndiaAI/PARAM compute") is still worthwhile.
- C-DAC's NPSF is in Pune, Maharashtra. A college near Pune might have an easier route through the NSM "nearby institution" quota, but this was not verified.
- The pipeline needs very little GPU time (see Q5), so the paperwork cost of government compute is not justified at the prototype stage.

### Gaps
- No official rate card was retrieved. The IndiaAI price calculator at compute.indiaai.gov.in/indiaaipricecalculator needs a login. The **Rs 67/GPU-hour figure in the brief was not found**; the figures found are around Rs 65 (average, secondary sources).
- What "Aligned Academic profile" means for undergraduate students in practice is not explained. No documented case of an undergraduate being approved was found.
- The NSM SoP is version 1.0 from 2021. Whether the 2026 rules (Rs 1 lakh credit, 20% external share) still apply is unconfirmed.
- No AICTE- or MeitY-specific compute grant for student hackathon teams was found within the search budget.
- Which PARAM systems are in Maharashtra (beyond PARAM Siddhi-AI at C-DAC Pune) and their student-access rules were not verified.

---

## Q3. Cloud credits for students (Azure, AWS, Google Cloud, GitHub Student Pack)

### Takeaway
Azure for Students is the most concrete offer: USD 100 of credit for 12 months, renewable, verified with a college email. The GitHub Student Developer Pack reportedly includes USD 200 of DigitalOcean credit. AWS Educate and Google Cloud education credits were not verified.

### Cited Findings
- Azure for Students gives USD 100 of credit for 12 months. If the credit runs out early and the account is not upgraded, the subscription is cancelled. After 12 months it can be renewed by signing up again. Eligibility: a full-time student at an accredited, degree-granting institution, verified through the institution's email address. One subscription per person. — [Microsoft Learn: Azure Education Hub FAQ](https://learn.microsoft.com/en-us/azure/education-hub/azure-dev-tools-teaching/program-faq)
- GitHub Student Developer Pack: about 80 partner offers, including USD 200 of DigitalOcean credit and free JetBrains IDEs. New free Copilot Pro sign-ups were paused in April 2026. This is a secondary source. — [TinyFish blog, 2026](https://www.tinyfish.ai/blog/free-ai-credits-for-students)

### Inferences
- USD 100 of Azure credit would cover a small CPU VM to host the Streamlit app or run a scheduled daily EFI job for the hackathon period. Students need an institutional email address that Microsoft recognises.
- DigitalOcean credit from the GitHub Pack could pay for a small always-on droplet to host the Streamlit demo without sleep limits.

### Gaps
- Whether Azure for Students needs a credit card for Indian students was not confirmed from an official page.
- The current terms of AWS Educate / AWS Academy credits and Google Cloud education credits (2026) were not checked.
- The current GitHub Pack partner list and DigitalOcean credit amount were not confirmed on education.github.com.

---

## Q4. Free hosting for the Streamlit demo (Streamlit Community Cloud, Hugging Face Spaces)

### Takeaway
Use Streamlit Community Cloud. It is free, with at most about 2.7 GB RAM and 2 CPU cores, and apps sleep after 12 hours without traffic. The dashboard must therefore show **precomputed, small** outputs, not raw model climate or ensemble files. Hugging Face Spaces **is no longer a free option for Streamlit**: running a Docker or Gradio Space now needs a paid plan, and Streamlit would have to run as a Docker Space.

### Cited Findings
**Streamlit Community Cloud**
- Resource limits (stated "as of February 2024"): CPU 0.078 cores minimum to 2 cores maximum; memory 690 MB minimum to 2.7 GB maximum; storage up to 50 GB. "These limits may change at any time without notice." — [Streamlit Docs: Manage your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)
- "All apps without traffic for 12 hours go to sleep." Anyone who can view the app can wake it. — [Streamlit Docs](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)
- Apps used by educational institutions or nonprofits, open-source projects, or apps that "benefit the world" can apply for more resources. — [Streamlit Docs](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)
- Apps deploy from a GitHub repository. Python dependencies go in `requirements.txt` and Linux packages in `packages.txt`. — [Streamlit Docs](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)

**Hugging Face Spaces**
- "Static Spaces are free for everyone. Gradio and Docker Spaces run on compute and require a paid plan to create: PRO for personal accounts…" Free personal accounts can still host up to 2 Gradio Spaces on ZeroGPU. The SDK options are Gradio, Docker and static HTML. — [HF Docs: Spaces Overview](https://huggingface.co/docs/hub/spaces-overview)
- The default CPU Basic hardware is 2 vCPU and 16 GB RAM with no hourly charge, but creating a compute Space needs a paid plan. Disk is 50 GB and does not persist. Spaces on free hardware sleep when unused. — [HF Docs: Spaces Overview](https://huggingface.co/docs/hub/spaces-overview)

### Inferences
- **2.7 GB RAM rules out computing EFI inside the Streamlit app.** The EFI and tracking steps should run offline (laptop or Kaggle) and write small files, such as per-run NetCDF/Zarr crops, GeoJSON tracks and PNG tiles, which the dashboard reads. A Maharashtra crop of EFI fields is only a few MB per run.
- To avoid a "sleeping app" during judging, open the app shortly before the demo, or host it on an Azure or DigitalOcean credit VM.
- A free fallback on Hugging Face would be a static Space (pre-rendered HTML/JS), not Streamlit.

### Gaps
- The Streamlit doc gives limits "as of February 2024". No newer figures were found. The rules on the number of private apps were not on the page that was read.
- Whether the HF paid-plan requirement applies to existing Spaces or only new ones was not checked.

---

## Q5. CPU feasibility: U-Net downscaler, lightweight downscaling and bias-correction baselines, TempestExtremes on laptops

### Takeaway
Every pipeline step except U-Net training is light on CPU. A small U-Net on a ~60x75 coarse grid (about 150x180 at 5 km) should train on a laptop CPU in **hours**, not days. This is an estimate from arithmetic; no published benchmark was found. Well-established CPU baselines exist and should be built first: quantile mapping and related methods (e.g. the ECMWF-affiliated `ibicus` package), and random-forest downscaling. TempestExtremes officially supports macOS and Linux, through conda-forge or CMake.

### Cited Findings
**TempestExtremes**
- Available on conda-forge: `conda install -c conda-forge tempest-extremes`. It can also be built with CMake. A `quick_make_unix.sh` script supports "common UNIX-based platforms such as MacOS and Linux." Windows support is "Experimental" and needs Visual Studio, netCDF and Microsoft MPI. MPI is optional (`-DENABLE_MPI=ON/OFF`). — [TempestExtremes GitHub README](https://github.com/ClimateGlobalChange/tempestextremes)
- Reference paper: Ullrich et al. (2021), TempestExtremes v2.1, Geosci. Model Dev. 14, 5023–5048. — [TempestExtremes GitHub README](https://github.com/ClimateGlobalChange/tempestextremes)

**Deep-learning downscaling over India (for context and as a benchmark)**
- Kumar et al. (IITM authors) compared DeepSD, ConvLSTM, **U-NET** and SR-GAN for downscaling IMD precipitation, checked the results against IMD stations, and found SR-GAN performed best. Published in Earth Science Informatics, 2023. — [arXiv:2207.00808](https://arxiv.org/abs/2207.00808)
- Other India monsoon DL downscaling work: [arXiv:2011.11313 (monsoon rainfall downscaling with DL)](https://arxiv.org/pdf/2011.11313); [JGR Atmospheres 2025, DL statistical downscaling for Indian summer monsoon rainfall](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2025JD044167)

**Lightweight, CPU-friendly baselines**
- **Random forests:** Prec-DWARF (Precipitation Downscaling With Adaptable Random Forests) "consistently outperforms the baseline" in its experiments. — [Water Resources Research 2016, doi:10.1002/2016WR019034](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1002/2016WR019034). A spatial random-forest method that downscales and calibrates satellite precipitation using high-resolution covariates. — [ResearchGate: Easy-to-use spatial RF downscaling-calibration](https://www.researchgate.net/publication/357225079_Easy-to-use_spatial_random-forest-based_downscaling-calibration_method_for_producing_precipitation_data_with_high_resolution_and_high_accuracy). SVM and RF statistical-learning spatial downscaling models. — [Hindawi/Wiley 2022](https://onlinelibrary.wiley.com/doi/10.1155/2022/3140872)
- **Quantile mapping / bias adjustment:** `ibicus` (repository under ecmwf-projects) implements LinearScaling, QuantileMapping, QuantileDeltaMapping, ECDFM, CDFt, ScaledDistributionMapping and ISIMIP. Several have `for_precipitation()` presets. It also includes evaluation metrics such as dry days, wet days, R10mm and R20mm. Reference: Spuler et al., GMD 17, 1249–1269, 2024. — [ibicus docs overview](https://ibicus.readthedocs.io/en/latest/getting_started/overview.html), [API reference](https://ibicus.readthedocs.io/en/latest/reference/api.html), [GitHub ecmwf-projects/ibicus](https://github.com/ecmwf-projects/ibicus)
- Quantile mapping "maps every quantile of the climate model distribution to the corresponding quantile in observations during the reference period," and most bias-adjustment methods build on it. Linear scaling corrects the mean difference, either additively or multiplicatively. — [ibicus docs](https://ibicus.readthedocs.io/en/latest/getting_started/overview.html)

### Inferences (no direct benchmarks; these are reasoned estimates)
- **U-Net CPU training estimate:** the fine grid is about 150x180 (12 km to 5 km is roughly 2.4x per axis). A small U-Net with about 1-2M parameters needs a few GFLOPs per sample for the forward and backward pass. With about 3,650 daily samples (10 years), one epoch is roughly tens of TFLOPs. At a realistic 50-200 GFLOPS on a laptop CPU running PyTorch, that is about 3-12 minutes per epoch, so 30-50 epochs take a few hours. **Feasible overnight on a laptop.** On a Kaggle P100/T4 it would take minutes. Shrinking the model (fewer channels, 3 levels) or cropping patches cuts this further.
- If any teammate has an Apple-silicon Mac, PyTorch's MPS backend can use the built-in GPU. This was not verified in this session.
- **Conservation constraint:** a cheap way to enforce it is a final layer that rescales each block of fine cells so its mean equals the coarse-cell value (multiplicative renormalisation). This adds negligible compute.
- **Build the baselines first:** (a) bilinear interpolation plus quantile mapping (`ibicus` QuantileMapping/QDM, precipitation preset), and (b) a random forest using elevation, distance to coast and the coarse field as predictors. Both run in minutes on a laptop and give the U-Net a reference to beat. Judges tend to value a model shown beating a sensible baseline.
- **EFI on a laptop:** EFI is a per-grid-point integral over the CDF of the model climate against the ensemble CDF. For a Maharashtra crop, process the 7-8 GB model climate in chunks with xarray/dask, or precompute model-climate quantiles once (e.g. 100 percentiles per grid point, per lead time and season). That cuts the working set to a few hundred MB and makes each forecast run's EFI take seconds to minutes on a CPU. If a laptop has only 8 GB RAM, do the one-off quantile precomputation on Kaggle (30 GB RAM).
- **TempestExtremes:** it is a compiled C++ tool built for large datasets, and a Maharashtra crop of about 35 MB per run is tiny for it, so runtime should be seconds. Windows laptops should use WSL2 or the conda-forge package rather than the experimental native build.
- **Overall:** with laptops, Kaggle (free), Streamlit Community Cloud (free) and optionally Azure for Students, the whole prototype can be built at zero cost. No step needs paid GPUs or government compute.

### Gaps
- No published wall-clock benchmark for training a small precipitation U-Net on a laptop CPU was found. The estimate above is arithmetic, not measured. **Run a one-epoch timing test early.**
- A source for hard-constrained (mass-conserving) DL downscaling layers was not retrieved in this session. Prior knowledge points to Harder et al., "Hard-Constrained Deep Learning for Climate Downscaling" (arXiv 2208.05424), but this was not verified here.
- `xclim.sdba` and `python-cmethods`, alternative Python bias-correction libraries, were not checked.
- Measured TempestExtremes runtimes on regional crops were not found.
