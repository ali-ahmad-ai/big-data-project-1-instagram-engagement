# Does posting time matter on Instagram? (Big Data Project 1)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ali-ahmad-ai/big-data-project-1-instagram-engagement/blob/main/Project_1_Notebook.ipynb)

By Ali Ahmad, F2023376095. A clothing brand wants to know what gets attention on Instagram and what to try next.

**Answer:** in this data, the hour and the day of posting make no clear difference. The size of the account and the verified badge do.

![Account size and badge](charts/02_account.png)
![Hour and day](charts/03_time.png)

**Recommendation:** do not search for a perfect hour. Test posts together with a larger, verified fashion account for four weeks.

The data is a public teaching file, probably computer-generated, and does not come from Pakistani clothing brands.

## Files

| File | Content |
|---|---|
| `Project_1_Notebook.ipynb` | Full analysis with results: checks, cleaning, statistics, charts, scaling test |
| `Project_1_Report.pdf` | Report |
| `charts/`, `results/` | Charts and numbers written by the notebook |
| `build/` | Source text of the notebook and the report |

## Run it

Press the Colab badge, then **Runtime > Run all**. The dataset downloads by itself. On your own computer:

    pip install pandas matplotlib scikit-learn jupyter
    jupyter notebook Project_1_Notebook.ipynb

The largest scaling file has 2 million rows and needs about 2 GB of memory.

## Source

Dataset: [mrudukp/social-media-sentiment-analysis](https://github.com/mrudukp/social-media-sentiment-analysis) by Mrudula KP, 2,260 posts. That repository states no licence, so the file is not copied here.
Column meanings are in section 2 of the report. Built with the help of an AI assistant (Claude).
