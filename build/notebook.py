# %% [markdown]
# # Does posting time matter on Instagram?
# **Big Data Analytics, Project 1** by Ali Ahmad, roll no. F2023376095
#
# A Pakistani clothing brand posts on Instagram. It wants to know which posts get attention and what to try next.
# This notebook checks three things a marketer can plan for: the **time of posting**, the **size of the account** and the **verified badge**.
#
# The data is a public teaching file with 2,260 posts. It does **not** come from Pakistani clothing brands, so the results show the method and are not facts about Pakistan.

# %% [markdown]
# ## 1. Get the data
# The file is downloaded from the repository that the teacher recommended. The link is fixed to one version, so the numbers stay the same.

# %%
import json, os, time
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

URL = "https://raw.githubusercontent.com/mrudukp/social-media-sentiment-analysis/9f81fe809d7cb37f7e1b3d666ed9cfffc47993d0/social_media_sentiment_raw.csv"
RAW = "data/social_media_sentiment_raw.csv"
for folder in ("data", "charts", "results"):
    os.makedirs(folder, exist_ok=True)
if not os.path.exists(RAW):
    pd.read_csv(URL, dtype=str, keep_default_na=False).to_csv(RAW, index=False)  # unchanged copy as a backup

raw = pd.read_csv(RAW)
print("Rows, columns:", raw.shape)
raw.head()

# %% [markdown]
# ## 2. What is one record?
# **One row is one post.** It is not a user, a comment or an advertising campaign.

# %%
kinds = {"platform": "category", "country": "category", "verified": "category", "sentiment": "category", "user": "category",
         "text": "text", "hashtags": "text", "timestamp": "date and time", "post_id": "identifier"}
pd.DataFrame({"stored as": raw.dtypes.astype(str), "kind of data": [kinds.get(c, "number") for c in raw], "missing": raw.isna().sum(),
              "different values": raw.nunique(), "example": raw.iloc[0].astype(str)})

# %%
print("Duplicate rows:", raw.duplicated().sum())
print("Impossible likes (below 0):", (raw["likes"] < 0).sum())
print("Spellings of the platform names:", sorted(raw["platform"].unique()))
print("Followers written with a comma:", raw["followers_count"].astype(str).str.contains(",").sum())
raw.describe().T

# %% [markdown]
# ## 3. Clean the data
# | Problem | What is done |
# |---|---|
# | `TWITTER` and `Twitter`, `usa  ` and `USA` | One spelling for each |
# | Followers such as `1,250` stored as text | Changed to numbers |
# | Likes of -1 | Set to missing, because nobody can have -1 likes |
# | Repeated posts | Only one copy is kept |
# | Missing values | Stay missing. Nothing is invented |
#
# **Engagement** means likes + shares + comments. If one of the three is missing, engagement is missing too.

# %%
NAMES = {"tiktok": "TikTok", "linkedin": "LinkedIn"}


def clean(d):
    d = d.copy()
    low = d["platform"].str.strip().str.lower()
    d["platform"] = low.map(NAMES).fillna(low.str.capitalize())
    d["country"] = d["country"].str.strip().str.lower()
    d["followers_count"] = pd.to_numeric(d["followers_count"].astype(str).str.replace(",", ""), errors="coerce")
    d["timestamp"] = pd.to_datetime(d["timestamp"])
    d["likes"] = d["likes"].where(d["likes"] >= 0)
    d["engagement"] = d["likes"] + d["retweets_shares"] + d["comments"]
    return d


posts = clean(raw).drop_duplicates()
assert posts["post_id"].is_unique
print(f"{len(raw):,} rows before, {len(posts):,} after. Exact copies: {raw.duplicated().sum()}, copies hidden by different spelling: {len(raw) - len(posts) - raw.duplicated().sum()}")

insta = posts[(posts["platform"] == "Instagram") & posts["engagement"].notna()].copy()
print(f"Instagram posts with complete engagement: {len(insta)}")
posts.groupby("platform")["engagement"].agg(["count", "mean", "median"]).round(1).sort_values("median", ascending=False)

# %% [markdown]
# The brand uses Instagram, so the rest of the analysis uses only Instagram posts. Mixing platforms would hide the answer, because TikTok and LinkedIn behave differently.

# %% [markdown]
# ## 4. How much engagement does a normal post get?

# %%
MAIN, SOFT, INK = "#0b6b75", "#b9d6d9", "#1b2432"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a94a3", "text.color": INK, "axes.labelcolor": INK,
                     "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 12, "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight"})
stats = insta["engagement"].describe(percentiles=[0.25, 0.5, 0.75, 0.9]).round(1)
print(stats)

fig, ax = plt.subplots(figsize=(7, 3.4))
ax.hist(insta["engagement"], bins=30, color=MAIN, edgecolor="white")
ax.set_ylim(0, 96)
for value, name, side in ((stats["50%"], "median", "right"), (stats["mean"], "mean", "left")):
    ax.axvline(value, color=INK, lw=1.4, ls="-" if name == "median" else "--")
    ax.text(value + (-1.5 if side == "right" else 1.5), ax.get_ylim()[1] * 0.96, f"{name} {value:.0f}", ha=side, va="top")
ax.set(title="A few very strong posts pull the mean up", xlabel="Likes + shares + comments", ylabel="Number of posts")
fig.savefig("charts/01_distribution.png")
plt.show()

# %% [markdown]
# The mean is higher than the median because of a few very strong posts. The **median** describes a normal post better, so it is used from here on.

# %% [markdown]
# ## 5. Three questions, one test
# Small groups always differ a little by luck. To see how much luck can do, the group labels are shuffled 2,000 times.
# If shuffled labels often give a gap as large as the real one, the real gap means nothing.

# %%
insta["size"] = pd.qcut(insta["followers_count"], 4, labels=["Smallest", "Small", "Large", "Largest"])
insta["time"] = pd.cut(insta["timestamp"].dt.hour, [-1, 5, 11, 17, 23], labels=["0-6 h", "6-12 h", "12-18 h", "18-24 h"])
insta["day"] = pd.Categorical(insta["timestamp"].dt.day_name().str[:3], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], ordered=True)


def compare(column, rounds=2000):
    """Median of each group, the gap between best and worst, and how often luck alone gives such a gap."""
    d = insta[[column, "engagement"]].dropna()
    values, codes = d["engagement"].to_numpy(), pd.factorize(d[column])[0]
    gap = lambda c: np.ptp([np.median(values[c == k]) for k in range(codes.max() + 1)])
    rng = np.random.default_rng(1)
    luck = np.array([gap(rng.permutation(codes)) for _ in range(rounds)])
    table = d.groupby(column, observed=True)["engagement"].agg(posts="count", median="median")
    return table, float(gap(codes)), float((luck >= gap(codes)).mean())


tests = {c: compare(c) for c in ("size", "verified", "time", "day")}
for column, (table, gap, chance) in tests.items():
    print(f"\n{column.upper()}: gap {gap:.1f}, reached by luck in {chance:.1%} of the shuffles")
    print(table.to_string())

# %%
def bars(ax, column, title, label):
    m = tests[column][0]["median"]
    ax.bar([str(x) for x in m.index], m, color=MAIN, width=0.62)
    for i, v in enumerate(m):
        ax.text(i, v + 1.2, f"{v:g}", ha="center")
    ax.set(title=title, ylim=(0, 95), xlabel=label)


fig, ax = plt.subplots(1, 2, figsize=(8.6, 3.5), sharey=True, gridspec_kw={"width_ratios": [2, 1]})
bars(ax[0], "size", "Bigger accounts get more", "Accounts in four equal groups by followers")
bars(ax[1], "verified", "Verified accounts too", "Verified badge")
ax[0].set_ylabel("Median engagement")
fig.savefig("charts/02_account.png")
plt.show()

fig, ax = plt.subplots(1, 2, figsize=(8.6, 3.5), sharey=True, gridspec_kw={"width_ratios": [1, 1.5]})
bars(ax[0], "time", "Time of day: almost flat", "Hour of posting")
bars(ax[1], "day", "Day of the week: small ups and downs", "Day of posting")
ax[0].set_ylabel("Median engagement")
fig.savefig("charts/03_time.png")
plt.show()

# %% [markdown]
# ### Is the badge only a sign of a bigger account?
# Verified accounts could simply have more followers. This is checked by comparing followers and by looking at the badge inside smaller and larger accounts.

# %%
known = insta.dropna(subset=["followers_count", "verified"])
rho = known["followers_count"].corr(known["engagement"], method="spearman")
half = np.where(known["followers_count"] > known["followers_count"].median(), "larger half", "smaller half")
inside = known.groupby([half, "verified"])["engagement"].agg(posts="count", median="median")
print("Median followers:", known.groupby("verified")["followers_count"].median().to_dict())
print(inside)

fig, ax = plt.subplots(figsize=(7, 3.8))
for badge, color, edge in (("No", SOFT, "none"), ("Yes", MAIN, "white")):
    p = known[known["verified"] == badge]
    ax.scatter(p["followers_count"], p["engagement"], s=30, color=color, edgecolor=edge, linewidth=0.6, label="Verified" if badge == "Yes" else "Not verified")
ax.set_xscale("log")
ax.set(title=f"More followers, more engagement (rank correlation {rho:.2f})", xlabel="Followers (log scale)", ylabel="Likes + shares + comments")
ax.legend(frameon=False, loc="upper left")
fig.savefig("charts/04_followers.png")
plt.show()

# %% [markdown]
# ## 6. What changes when the data grows?
# The same work is repeated on 2,000, 20,000, 200,000 and 2,000,000 rows. The larger files are **copies of the same 2,000 posts**. They test the computer. They are not new evidence about Instagram.

# %%
def analyse(d):
    return d.groupby(["platform", d["timestamp"].dt.hour])["engagement"].agg(["count", "mean", "median"])


rows, base = [], pd.read_csv(RAW).head(2000)
for times in (1, 10, 100, 1000):
    path = "data/scale.csv"
    pd.concat([base] * times).to_csv(path, index=False)
    best = None
    for _ in range(1 if times == 1000 else 3):                       # the best of three runs, except for the largest file
        t0 = time.perf_counter()
        d = pd.read_csv(path)
        t1 = time.perf_counter()
        d = clean(d)
        t2 = time.perf_counter()
        analyse(d)
        t3 = time.perf_counter()
        run = dict(rows=2000 * times, file_mb=os.path.getsize(path) / 1e6, memory_mb=d.memory_usage(deep=True).sum() / 1e6, load_s=t1 - t0, clean_s=t2 - t1, analyse_s=t3 - t2, total_s=t3 - t0)
        best = run if best is None or run["total_s"] < best["total_s"] else best
    rows.append(best)
scale = pd.DataFrame(rows)
scale.to_csv("results/scaling.csv", index=False)
scale.round(3)

# %% [markdown]
# ### A small step towards Big Data tools
# Spark splits data into parts, works on each part and joins the results. The same idea works in Pandas: read 100,000 rows at a time and add up counts and sums.
# The computer then never holds the whole file. A mean can be joined this way. A median cannot, which is one reason why real tools are more complex.

# %%
t0, parts, largest = time.perf_counter(), [], 0
for part in pd.read_csv(path, chunksize=100_000):
    part = clean(part)
    largest = max(largest, part.memory_usage(deep=True).sum() / 1e6)
    parts.append(part.groupby("platform")["engagement"].agg(["count", "sum"]))
joined = pd.concat(parts).groupby(level=0).sum()
joined["mean"] = joined["sum"] / joined["count"]
seconds = time.perf_counter() - t0
assert np.allclose(joined["mean"], d.groupby("platform")["engagement"].mean())
print(f"Same means as before. Table in memory: {largest:.0f} MB instead of {rows[-1]['memory_mb']:,.0f} MB, time {seconds:.1f} s")
os.remove(path)

fig, ax = plt.subplots(figsize=(7, 3.4))
left = np.zeros(4)
for step, name, color in (("load_s", "Load", MAIN), ("clean_s", "Clean", "#e0a03a"), ("analyse_s", "Analyse", "#7a5ea8")):
    share = (scale[step] / scale["total_s"] * 100).to_numpy()
    ax.barh(range(4), share, left=left, color=color, edgecolor="white", linewidth=2, label=name, height=0.6)
    left += share
ax.set_yticks(range(4), [f"{r:,} rows\n{t:.2f} s" for r, t in zip(scale["rows"], scale["total_s"])])
ax.invert_yaxis()
ax.set(title="Where the time goes", xlabel="Share of the total time (%)")
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2))
fig.savefig("charts/05_scaling.png")
plt.show()

# %% [markdown]
# ## 7. Next techniques: classification, clustering, regression
# | Technique | Question for the brand | Evidence needed |
# |---|---|---|
# | Classification | Will this post do better than the account's normal post? | A label made from past posts, tested on newer posts |
# | Clustering | Which groups of similar posts does the brand have? | Features on the same scale, and groups that make sense to a person |
# | Regression | How many likes can a post expect? | A smaller error than a simple guess |
#
# Here is a small regression. It predicts likes from things that are known **before** posting. Shares and comments are left out, because they are only known afterwards. Using them would be data leakage.

# %%
from sklearn.linear_model import LinearRegression

m = known.dropna(subset=["likes"]).sort_values("timestamp")
X = pd.DataFrame({"followers (log)": np.log10(m["followers_count"]), "verified": (m["verified"] == "Yes").astype(int), "hour": m["timestamp"].dt.hour})
cut = int(len(m) * 0.8)                                                # learn from the older 80%, test on the newest 20%
real = m["likes"].iloc[cut:]
error = {}
for name, columns in {"Hour only": ["hour"], "Followers and badge": ["followers (log)", "verified"]}.items():
    model = LinearRegression().fit(X[columns].iloc[:cut], m["likes"].iloc[:cut])
    error[name] = float((model.predict(X[columns].iloc[cut:]) - real).abs().mean())
error["Always guess the median"] = float((real - m["likes"].iloc[:cut].median()).abs().mean())
print(f"Tested on the newest {len(real)} posts. Average error in likes:")
for name, e in sorted(error.items(), key=lambda x: -x[1]):
    print(f"  {name}: {e:.1f}")

# %% [markdown]
# ## 8. Answer for the marketing team

# %%
size, badge, hours = (tests[c][0]["median"] for c in ("size", "verified", "time"))
print(f"""FINDING 1  Posting time makes no clear difference. The medians for the four parts of the day lie between {hours.min():g} and {hours.max():g}.
FINDING 2  The account matters. The median rises from {size.iloc[0]:g} in the smallest accounts to {size.iloc[-1]:g} in the largest, and verified accounts reach {badge['Yes']:g} against {badge['No']:g}.
ACTION     Do not search for a perfect hour. Test partner posts: for 4 weeks, publish half of the new posts together with a larger, verified fashion account, and compare the medians.
           Choose which posts are shared by lot, so that both halves are alike.
LIMITATION These are not Pakistani brands. The file does not say which time zone it uses, so the hours are uncertain. The data also shows a connection, not a cause. A badge may come with fame, and fame may bring the likes.""")

summary = dict(raw=len(raw), clean=len(posts), exact=int(raw.duplicated().sum()), insta=len(insta), bad_likes=int((raw["likes"] < 0).sum()), missing={k: int(v) for k, v in raw.isna().sum().items() if v},
               stats={k: float(v) for k, v in stats.items()}, rho=float(rho), followers=known.groupby("verified")["followers_count"].median().to_dict(),
               tests={c: dict(groups={str(k): [int(r["posts"]), float(r["median"])] for k, r in t.iterrows()}, gap=g, chance=p) for c, (t, g, p) in tests.items()},
               inside={" / ".join(k): [int(r["posts"]), float(r["median"])] for k, r in inside.iterrows()}, scale=rows, parts=dict(memory_mb=float(largest), seconds=seconds), error=error, tested=len(real))
with open("results/summary.json", "w") as f:
    json.dump(summary, f, indent=1)
