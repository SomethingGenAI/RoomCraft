# ROO-123 furniture retrieval development results

Run from the repository root with a free-tier Gemini key in the ignored `.env` file:

```sh
uv sync --locked
uv run python eval/furniture_retrieval_dev.py > /tmp/roomcraft-furniture-retrieval.json
```

The [query set](furniture_retrieval.jsonl) contains ten synthetic development queries.
The [recorded run](furniture_retrieval_run.json) includes exact variant IDs, cosine scores,
widths, item prices, and provider timings and token counts. The script reuses the project's
Gemini query embedder and catalogue ranking. It validates the saved 80-product snapshot at
its recorded review instant, 30 November 2026 at 18:44:53 UTC, for delivery to postcode
80331. It uses `gemini-embedding-2` revision 2, 768 dimensions and the existing
`embedding_query_v1.txt` template. Category, item price and assembled width are hard
filters. Item price uses the validated catalogue's complete selection price, excluding
delivery. Width is the catalogue's width field in its recorded orientation.

Relevance labels were set before the run from catalogue descriptions and style tags.
Examples include a white finish, brass with a white shade, and built-in storage. Every
returned variant is checked against the hard filters and scored against these labels.
Labels reflect catalogue evidence. Human style ratings and physical checks are pending.

| Query | Candidates | Relevant in top 3 | Observation |
| --- | ---: | ---: | --- |
| Light-wood desk | 4 | 2/3 | Two sizes of the same oak-effect desk ranked first and second. |
| Compact light-oak coffee table | 5 | 2/3 | Both relevant finishes ranked above the dark table. |
| White side table | 5 | 2/3 | The top two were white LACK variants. |
| Black dining chair | 7 | 3/3 | All three black chairs ranked above the other colours. |
| Green two-seat sofa | 3 | 1/3 | The green KLIPPAN ranked first, followed by two other finishes. |
| Yellow armchair | 2 | 1/2 | The yellow STRANDMON ranked first. |
| Wooden stool with storage | 3 | 1/3 | PERJOHAN ranked first. One case gives limited evidence about feature matching. |
| Brass floor lamp with white shade | 5 | 1/3 | The brass ÅRSTID ranked first, followed by a nickel variant. |
| Red side table | 7 | 0/3 | The catalogue has no red match. Ranking still returned other finishes. |
| Desk at most 60 cm wide | 0 | 0/0 | The width filter removed all desks. |

- A relevant result ranked first in **8 of 8 queries with an eligible relevant product**.
- **13 of 26 returned items** matched the preset relevance labels, including the red
  side-table query. The 26 returned items all passed the hard filters.
- All ten calls succeeded. The provider reported **215 input tokens**. RoomCraft's
  standard-rate estimate was **USD 0.000043**. This figure is an estimate from the provider
  adapter, not a billing receipt.

The existing photo rankings are a reasonable development baseline for these examples.
The results support testing more feature-specific cases before adding product-description
embeddings. They also show a separate issue worth testing: what the search should return
when candidates pass the hard filters but none match the user's requested style. These
are development results for the fixed catalogue and do not establish room fit, live stock,
or final course KPI performance.
