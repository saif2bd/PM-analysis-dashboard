

# Metropolitan PM2.5 Air Quality & Monitoring Completeness Dashboard

### Interactive Data Visualization for Data-Driven Environmental Decision Making

<p align="center">
  <a href="https://pm-analysis-dashboard.streamlit.app/">
    <img src="https://img.shields.io/badge/Live_Dashboard-Visit_App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
  </a>
  <a href="https://github.com/saif2bd/PM-analysis-dashboard">
    <img src="https://img.shields.io/badge/GitHub-Source_Code-181717?style=for-the-badge&logo=github&logoColor=white" />
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Framework-Streamlit-FF4B4B?logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/Visualization-Plotly-3F4F75?logo=plotly&logoColor=white" />
  <img src="https://img.shields.io/badge/Testing-Pytest-0A9EDC?logo=pytest&logoColor=white" />
  <img src="https://img.shields.io/badge/Domain-Environment-2E8B57" />
</p>

---

## 📌 Project Information

<div align="center">
<table align="center">
  <tr><th>Item</th><th>Details</th></tr>
  <tr><td>Course</td><td>CCS3133 – Information Visualisation</td></tr>
  <tr><td>University</td><td>Albukhary International University</td></tr>
  <tr><td>School</td><td>School of Computing and Informatics</td></tr>
  <tr><td>Semester</td><td>Semester 1 (2026/2027-UGP)</td></tr>
  <tr><td>Lecturer</td><td>Assoc. Prof. Ts. Dr. Leelavathi Rajamanickam</td></tr>
  <tr><td>Submission</td><td>22 December 2026</td></tr>
  <tr><td>Domain</td><td>Environment – Air Quality</td></tr>
</table>
</div>

### 👥 Project Team

<div align="center">
<table align="center">
  <tr><th>Team Member</th><th>Student ID</th></tr>
  <tr><td>Win Yan Naing Htut</td><td>AIU24102196</td></tr>
  <tr><td>Mohammad Saiful Islam</td><td>AIU23102302</td></tr>
  <tr><td>Nay Paing Oo</td><td>AIU24102194</td></tr>
  <tr><td>Jahid Hassan Noor</td><td>AIU24102058</td></tr>
</table>
</div>

---

## 📖 Overview

An interactive, multi-page dashboard analysing **PM2.5 air pollution and monitoring completeness** across 10 major metropolitan areas in the United States.

The project analyses daily measurements from **92 monitoring sites between 2021 and 2024**, using interactive visualizations to explore pollution trends, seasonal patterns, geographical relationships, missing observations, and monitoring reliability.

### 🎯 Key Objectives

- Compare PM2.5 concentrations across metropolitan areas.
- Identify temporal trends, seasonal patterns, and unusual pollution episodes.
- Analyse missing observations and monitoring gaps.
- Improve transparency in data preprocessing and outlier detection.
- Investigate correlations between neighbouring monitoring stations.

## 📊 Dataset at a Glance

<details>
<summary><b>Dataset statistics</b></summary>

<div align="center">
<table align="center">
  <tr><th>Metric</th><th>Value</th></tr>
  <tr><td>Monitoring sites</td><td>92</td></tr>
  <tr><td>Metropolitan areas</td><td>10</td></tr>
  <tr><td>Analysis period</td><td>2021–2024</td></tr>
  <tr><td>Raw records</td><td>3,242,020</td></tr>
  <tr><td>Observed site-days</td><td>129,372</td></tr>
  <tr><td>Expected site-day grid</td><td>134,412</td></tr>
  <tr><td>Monitoring coverage</td><td>96.25%</td></tr>
</table>
</div>

**Data sources:**

- [US EPA AirData](https://aqs.epa.gov/aqsweb/airdata/download_files.html) – PM2.5 daily summary data (parameter 88101).
- EPA Site Register (`aqs_sites`) – Monitoring-site characteristics.
- US Census Bureau – July 2023 CBSA metropolitan delineation.

</details>

## 🖥️ Dashboard Features

The dashboard contains six interactive analytical pages:

<div align="center">
<table align="center">
  <tr><th>Page</th><th>Key Features</th></tr>
  <tr><td><b>1. Overview</b></td><td>KPIs, monitoring-site map, metro rankings, key findings, and data coverage.</td></tr>
  <tr><td><b>2. Trends & Seasonality</b></td><td>Daily/weekly/monthly trends, seasonal heatmaps, and 95% confidence intervals.</td></tr>
  <tr><td><b>3. Distribution & Comparison</b></td><td>Histograms, box plots, descriptive statistics, and correlation analysis.</td></tr>
  <tr><td><b>4. Data Quality & Missingness</b></td><td>Missing-data patterns, monitoring gaps, outlier analysis, and preprocessing exclusions.</td></tr>
  <tr><td><b>5. Spatial Relationships</b></td><td>Distance-correlation analysis, distance bands, and monitoring-pair comparisons.</td></tr>
  <tr><td><b>6. Dataset, Methods & Evaluation</b></td><td>Data dictionary, preprocessing documentation, methodology, limitations, and evaluation.</td></tr>
</table>
</div>

### ⚙️ Interactive Functionality

- Shared metropolitan and date filters.
- Additional year, month, site, and outlier filters.
- Persistent filters across dashboard pages.
- Interactive charts and statistical summaries.
- CSV data downloads.
- Dynamic analytical insights.

## 🔬 Data Preprocessing

<div align="center">
<table align="center">
  <tr><th>Issue</th><th>Treatment</th></tr>
  <tr><td>Measurement duration</td><td>Retained 1-hour sampling summaries.</td></tr>
  <tr><td>Exceptional events</td><td>Removed excluded duplicates when included readings existed.</td></tr>
  <tr><td>Measurement methods</td><td>Applied T640 measurement-lineage selection.</td></tr>
  <tr><td>Insufficient support</td><td>Removed days with fewer than 18 hourly values.</td></tr>
  <tr><td>Duplicate/co-located sites</td><td>Retained representative monitoring series.</td></tr>
  <tr><td>Invalid records</td><td>Checked PM2.5 values and geographical coordinates.</td></tr>
  <tr><td>Outliers</td><td>Flagged using robust z-scores and neighbour disagreement.</td></tr>
  <tr><td>Missing observations</td><td>Preserved missing values without imputation.</td></tr>
</table>
</div>

## 🛠️ Technology Stack

<p align="center">
  <img src="https://skillicons.dev/icons?i=python,git,github,vscode" alt="Python, Git, GitHub and VS Code" />
</p>

<div align="center">
<table align="center">
  <tr><th>Technology</th><th>Purpose</th></tr>
  <tr><td>Python</td><td>Data processing and analytical calculations</td></tr>
  <tr><td>Streamlit</td><td>Interactive dashboard development</td></tr>
  <tr><td>Plotly</td><td>Interactive data visualization</td></tr>
  <tr><td>Pandas / NumPy</td><td>Data manipulation and numerical analysis</td></tr>
  <tr><td>Pytest</td><td>Automated testing</td></tr>
  <tr><td>Git / GitHub</td><td>Version control and source-code management</td></tr>
</table>
</div>

## 📁 Project Structure

```text
PM-analysis-dashboard/
│
├── app.py
├── app_pages/
│   ├── 1_Overview.py
│   ├── 2_Trends_and_Seasonality.py
│   ├── 3_Distribution_and_Comparison.py
│   ├── 4_Data_Quality_and_Missingness.py
│   ├── 5_Spatial_Relationships.py
│   └── 6_Dataset_Methods_and_Evaluation.py
│
├── src/
│   ├── config.py
│   ├── data_loader.py
│   ├── filters.py
│   ├── statistics.py
│   ├── charts.py
│   ├── insights.py
│   ├── content.py
│   └── ui.py
│
├── scripts/
├── data/
├── tests/
├── .streamlit/
├── team_info.toml
├── requirements.txt
├── README.md
├── DATA_PROVENANCE.md

```

## 🚀 Installation & Setup

**Prerequisites:** Python 3.11 or newer and Git.

```bash
# Clone repository
git clone https://github.com/saif2bd/PM-analysis-dashboard.git

# Enter project directory
cd PM-analysis-dashboard

# Create virtual environment
python -m venv .venv
```

**Activate environment:**

Windows:

```powershell
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

**Install dependencies and launch:**

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL provided by Streamlit (normally `http://localhost:8501`).

## 🧪 Testing

Run the automated test suite:

```bash
python -m pytest -q
```

Tests cover data integrity, schema validation, statistical calculations, filtering, chart generation, and dashboard page rendering under different filter configurations.

## ⚠️ Limitations

- Analysis covers only 10 metropolitan areas and 92 monitoring sites.
- Daily monitor measurements do not represent personal exposure or health effects.
- Weather and emission-source variables are not included.
- Some spatial correlations and reference panels use fixed notebook exports.
- Imputation results are not included because the experiment remains at pilot stage.
- No formal usability study has been conducted.

## 📚 Additional Documentation

<div align="center">
<table align="center">
  <tr><th>File</th><th>Description</th></tr>
  <tr><td><code>DATA_PROVENANCE.md</code></td><td>Dataset sources, files, checksums, and coverage.</td></tr>
  <tr><td><code>RUBRIC_COVERAGE.md</code></td><td>Project rubric and requirement mapping.</td></tr>
  <tr><td><code>README.md</code></td><td>Project overview and setup instructions.</td></tr>
</table>
</div>

## 🔄 Updating the Dataset

After updating the original project notebook, regenerate the dashboard data:

```bash
python scripts/prepare_dashboard_data.py
```

Then validate the updated data:

```bash
python -m pytest -q
```

The dashboard operates independently using its own local data copies and relative paths without modifying the original PM2.5 research project.

---

<p align="center">
  <b>Developed by Team CCS3133 – Information Visualisation</b> assignment team
  <br/>
  School of Computing and Informatics
  <br/>
  Albukhary International University
  <br/><br/>
  <i>Turning air-quality data into meaningful environmental insights.</i>
</p>

