import requests
import pandas as pd
import networkx as nx
import time
from itertools import combinations

headers = {"User-Agent": "skincare-network-study/1.0"}

def get_posts(subreddit, limit=500):
    posts = []
    after = None

    while len(posts) < limit:
        url = f"https://www.reddit.com/r/{subreddit}/top.json?t=month&limit=100"
        if after:
            url += f"&after={after}"

        response = requests.get(url, headers=headers)

        if response.status_code == 429:
            print("Rate limited — waiting 60 seconds...")
            time.sleep(60)
            continue

        data = response.json()["data"]

        for post in data["children"]:
            p = post["data"]
            if not p["author"] or p["author"] == "[deleted]":
                continue
            posts.append({
                "author":       p["author"],
                "subreddit":    subreddit,
                "post_id":      p["id"],
                "score":        p["score"],
                "num_comments": p["num_comments"],
                "created_utc":  p["created_utc"]
            })

        after = data.get("after")
        if not after:
            break

        time.sleep(2)

    return posts


target_subs = [
    'SkincareAddiction', 'AsianBeauty', 'acne',
    '30PlusSkinCare', 'tretinoin', 'NaturalBeauty',
    'MenSkincare', 'Rosacea', 'HaircareScience', 'DIYBeauty'
]

all_posts = []
for sub in target_subs:
    print(f"Collecting r/{sub}...")
    all_posts.extend(get_posts(sub, limit=500))
    time.sleep(3)

df = pd.DataFrame(all_posts)
print(f"\nCollected {len(df):,} posts from {df['author'].nunique():,} unique authors")

sub_authors = df.groupby('subreddit')['author'].apply(list).to_dict()

edge_weights = {}
for sub, authors in sub_authors.items():
    unique_authors = list(set(authors))
    for a, b in combinations(unique_authors, 2):
        key = tuple(sorted([a, b]))
        edge_weights[key] = edge_weights.get(key, 0) + 1

G = nx.Graph()
for (u, v), w in edge_weights.items():
    G.add_edge(u, v, weight=w)

print(f"Graph: {G.number_of_nodes():,} nodes, {G.number_of_edges():,} edges")

print("\nCalculating betweenness centrality (this may take a few minutes)...")
betweenness = nx.betweenness_centrality(G, weight="weight", normalized=True)

ranked = sorted(betweenness.items(), key=lambda x: x[1], reverse=True)

print("\nTop 20 cross-community connectors:")
print(f"{'Username':<30} {'BC Score':<12} {'Subreddits Active In'}")
print("-" * 60)
for username, score in ranked[:20]:
    subs_active = df[df['author'] == username]['subreddit'].nunique()
    print(f"{username:<30} {score:<12.3f} {subs_active}")

results = []
for username, score in ranked[:50]:
    subs_active = df[df['author'] == username]['subreddit'].nunique()
    sub_list = ', '.join(df[df['author'] == username]['subreddit'].unique())
    results.append({
        "username":          username,
        "betweenness_score": round(score, 4),
        "subreddits_count":  subs_active,
        "subreddits":        sub_list
    })

results_df = pd.DataFrame(results)
results_df.to_csv("top_connectors.csv", index=False)
print("\nSaved top 50 connectors to top_connectors.csv")