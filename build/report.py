"""Write Project_1_Report.docx. Every number comes from results/summary.json, which the notebook writes."""
import json

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

REPO = "https://github.com/ali-ahmad-ai/big-data-project-1-instagram-engagement"
with open("results/summary.json") as f:
    R = json.load(f)
T, S, big = R["tests"], R["stats"], R["scale"][-1]
med = lambda test, group: f"{T[test]['groups'][group][1]:g}"                   # noqa: E731
luck = lambda p: "less than 0.1%" if p < 0.001 else f"{p:.0%}"                 # noqa: E731
hours, days = ([m for _, m in T[t]["groups"].values()] for t in ("time", "day"))

doc = Document()
s = doc.sections[0]
s.page_width, s.page_height = Inches(8.27), Inches(11.69)
s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)
for style, size in [("Normal", 11), ("Title", 24), ("Heading 1", 15)]:
    f = doc.styles[style].font
    f.name, f.size, f.color.rgb = "Calibri", Pt(size), RGBColor(0x1B, 0x24, 0x32)
    rf = doc.styles[style].element.get_or_add_rPr().get_or_add_rFonts()
    for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rf.attrib.pop(qn("w:" + a), None)
doc.styles["Normal"].paragraph_format.space_after = Pt(8)
para, h, FIG = doc.add_paragraph, doc.add_heading, [0]


def points(*items):
    for name, text in items:
        q = para(style="List Bullet")
        q.add_run(name + " ").bold = True
        q.add_run(text)


def link(label, url):
    q = para(label)
    q.paragraph_format.space_after = Pt(3)
    a = OxmlElement("w:hyperlink")
    a.set(qn("r:id"), doc.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True))
    run = q.add_run(url)
    run.font.color.rgb, run.underline, run.font.size = RGBColor(0x1F, 0x4F, 0xD8), True, Pt(10)
    a.append(run._r)
    q._p.append(a)


def table(head, rows, widths):
    t = doc.add_table(rows=0, cols=len(head), style="Table Grid")
    t.autofit = False
    for c, w in zip(t.columns, widths):
        c.width = Inches(w)
    for n, row in enumerate([head] + rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].width = Inches(widths[i])
            q = cells[i].paragraphs[0]
            q.paragraph_format.space_after = q.paragraph_format.space_before = Pt(2)
            q.paragraph_format.keep_with_next = n < len(rows)
            run = q.add_run(str(v))
            run.font.size, run.bold = Pt(10), n == 0
            if n == 0:
                sh = OxmlElement("w:shd")
                for k, val in (("val", "clear"), ("color", "auto"), ("fill", "DCEBEC")):
                    sh.set(qn("w:" + k), val)
                cells[i]._tc.get_or_add_tcPr().append(sh)
        t.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    para().paragraph_format.space_after = Pt(2)


def picture(name, caption, width):
    q = para()
    q.paragraph_format.keep_with_next = True
    q.add_run().add_picture(f"charts/{name}.png", width=Inches(width))
    FIG[0] += 1
    r = para(f"Figure {FIG[0]}. {caption}").runs[0]
    r.italic, r.font.size = True, Pt(10)


para("Does posting time matter on Instagram?", "Title")
para("Big Data Analytics, Project 1: social media analysis for a clothing brand")
para("Name: Ali Ahmad     Roll no.: F2023376095     Date: 30 December 2026")
link("Code and notebook: ", REPO)

h("1. Answer", 1)
para("A Pakistani clothing brand wants to know what gets attention on Instagram and what to try next. This project looks at three things: posting time, account size and the verified badge.")
points(("Posting time makes no clear difference.", f"The median engagement lies between {min(hours):g} and {max(hours):g} in all four parts of the day."),
       ("The account matters.", f"The median rises from {med('size', 'Smallest')} in the smallest accounts to {med('size', 'Largest')} in the largest. Verified accounts reach {med('verified', 'Yes')}, others {med('verified', 'No')}."),
       ("Recommendation:", "do not search for a perfect hour. For four weeks, publish half of the new posts together with a larger, verified fashion account and compare the medians. Choose these posts by lot, so that both halves are alike."))
para("The data is a public teaching file and does not come from Pakistani brands. The results show the method. They are not facts about Pakistan.")

h("2. Data", 1)
para(f"The file comes from the recommended repository mrudukp/social-media-sentiment-analysis. It has {R['raw']:,} rows and 13 columns, covers five platforms and 12 countries, and runs from January 2023 to December 2024. "
     "One row is one post. The repository states no licence and does not say how the data was collected, and only 150 different texts occur, so the posts are probably computer-generated. The file is therefore downloaded by the notebook and not copied into this project.")
table(["Column", "Kind", "Meaning"], [
    ["post_id", "Identifier", "Number of the post"], ["timestamp", "Date and time", "When it was posted. The time zone is not stated"], ["platform, country", "Category", "Where it was posted"],
    ["user, verified", "Category", "Account name and verified badge (Yes or No)"], ["followers_count", "Number", "Followers of the account"], ["text, hashtags", "Text", "Words of the post and its hashtags"],
    ["likes, retweets_shares, comments", "Number", "Reactions to the post"], ["sentiment", "Category", "Positive, neutral or negative"]], [2.1, 1.2, 2.95])

h("3. Quality checks and cleaning", 1)
m = R["missing"]
table(["Problem", "Found", "What was done"], [
    ["Exact copies of a row", R["exact"], "Removed"], ["Copies hidden by different spelling", R["raw"] - R["clean"] - R["exact"], "Removed after the names were made equal"],
    ["Likes of -1", R["bad_likes"], "Set to missing"], ["Missing followers", m["followers_count"], "Kept as missing"], ["Missing comments", m["comments"], "Kept as missing, no engagement value"],
    ["Missing verified, country, sentiment", f"{m['verified']}, {m['country']}, {m['sentiment']}", "Kept as missing"], ["Posts without hashtags", m["hashtags"], "Kept"]], [2.6, 0.9, 2.75])
para(f"{R['clean']:,} posts remain. The brand uses Instagram, so the analysis uses the {R['insta']} Instagram posts with complete numbers. Engagement means likes, shares and comments together.")

h("4. Statistics", 1)
table(["Mean", "Median", "Standard deviation", "Middle half", "Lowest", "Highest"], [[f"{S['mean']:.1f}", f"{S['50%']:g}", f"{S['std']:.1f}", f"{S['25%']:g} to {S['75%']:g}", f"{S['min']:g}", f"{S['max']:g}"]], [0.9, 0.9, 1.45, 1.2, 0.9, 0.9])
para("A few very strong posts pull the mean up. The median describes a normal post better, so all comparisons use it.")
picture("01_distribution", "Engagement of the Instagram posts.", 4.6)

h("5. What makes a difference?", 1)
para("Small groups always differ a little by luck. For each comparison, the group labels were therefore shuffled 2,000 times. The last column shows how often luck alone gave a gap as large as the real one.")
table(["Comparison", "Medians", "Gap", "Same gap by luck"], [
    ["Account size, four equal groups", f"{med('size', 'Smallest')} to {med('size', 'Largest')}", f"{T['size']['gap']:g}", luck(T["size"]["chance"])],
    ["Verified badge", f"{med('verified', 'No')} and {med('verified', 'Yes')}", f"{T['verified']['gap']:g}", luck(T["verified"]["chance"])],
    ["Part of the day", f"{min(hours):g} to {max(hours):g}", f"{T['time']['gap']:g}", luck(T["time"]["chance"])],
    ["Day of the week", f"{min(days):g} to {max(days):g}", f"{T['day']['gap']:g}", luck(T["day"]["chance"])]], [2.5, 1.4, 0.8, 1.55])
picture("02_account", "Median engagement by account size and badge.", 5.4)
picture("03_time", "Median engagement by hour and day.", 5.4)
i = R["inside"]
para(f"Verified accounts also have more followers: {R['followers']['Yes']:,.0f} against {R['followers']['No']:,.0f} in the middle. But the badge is not only a sign of size. Among smaller accounts the medians are "
     f"{i['smaller half / Yes'][1]:g} with and {i['smaller half / No'][1]:g} without the badge, among larger ones {i['larger half / Yes'][1]:g} and {i['larger half / No'][1]:g}. Only {T['verified']['groups']['Yes'][0]} posts come from verified accounts, so this result needs more data.")
picture("04_followers", "Every dot is one Instagram post.", 4.6)

h("6. What changes when the data grows?", 1)
para("The same work was repeated on larger files. They are copies of the same 2,000 posts, so they test the computer and are not new evidence about Instagram.")
table(["Rows", "File", "Memory", "Load", "Clean", "Analyse", "Total"], [[f"{r['rows']:,}", f"{r['file_mb']:,.1f} MB", f"{r['memory_mb']:,.0f} MB"] + [f"{r[k]:.3f} s" for k in ("load_s", "clean_s", "analyse_s", "total_s")] for r in R["scale"]],
      [1.05, 0.95, 0.95, 0.8, 0.8, 0.85, 0.85])
share = (big["load_s"] + big["clean_s"]) / big["total_s"]
para(f"Pandas did not fail at 2 million rows. Loading and cleaning took {share:.0%} of the time, and the table needed {big['memory_mb'] / big['file_mb']:.1f} times as much memory as the file.")
picture("05_scaling", "Share of the time for each step.", 4.4)
para(f"Reading the largest file in parts of 100,000 rows gave the same means with {R['parts']['memory_mb']:.0f} MB in memory instead of {big['memory_mb']:,.0f} MB. Spark works in a similar way, but on many processors or computers at once. "
     "It becomes useful when the data no longer fits into one computer, when the work is repeated often, or when it must finish faster. For 2,000 posts, Pandas is the better choice because it is simpler.")

h("7. Classification, clustering and regression", 1)
points(("Classification", "could tell whether a new post will do better than the normal post of the account. It needs labels made from past posts."),
       ("Clustering", "could find groups of similar posts. The features must first be put on the same scale."),
       ("Regression", f"was tried in a small test. It predicted likes for the newest {R['tested']} posts from facts known before posting. Followers and badge gave an average error of {R['error']['Followers and badge']:.1f} likes, "
                      f"always guessing the median gave {R['error']['Always guess the median']:.1f}, and the hour alone gave {R['error']['Hour only']:.1f}. Shares and comments were left out, because they are known only after posting."))

h("8. Limitations", 1)
points(("Source:", "the posts are not from Pakistani clothing brands and are probably computer-generated."), ("Time:", "the file does not state the time zone, so the hours may not be local hours."),
       ("Cause:", "the data shows a connection, not a cause. A badge may come with fame, and fame may bring the likes. Only the four-week test can show whether partner posts help."),
       ("Content:", "the file does not say whether a post is a photo or a video, or which product it shows."))

h("9. Where each part of the task is", 1)
table(["Asked for", "Marks", "Section"], [["Data understanding and course concepts", 1, "2, 6, 7"], ["Cleaning and quality checks", 1, "3"], ["EDA and statistics", 2, "4, 5"], ["Charts and interpretation", 2, "4, 5"],
                                          ["Scaling experiment and tool justification", 2, "6"], ["Analytics concept, recommendation and presentation", 2, "1, 7, 8"]], [4.1, 0.8, 1.35])
para("To run the project, open the notebook from the repository in Google Colab and choose Runtime > Run all. The dataset is by Mrudula KP. The analysis was made with the help of an AI assistant (Claude), including the code and this report.")
doc.save("Project_1_Report.docx")
