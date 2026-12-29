# The checkout grille

A camera can only see the counter through the gaps in a fixed grille. Each basket was emptied and spread out three different ways. Can you reconstruct the exact till slip for every basket?

In /workspace/baskets, B01 through B29 are separate baskets. The three photographs a, b and c for a basket show the same stock keeping units (SKUs) in the same quantities, rearranged. Count the contents once. The horizontal openings are 10 pixels high on a 32-pixel pitch. Some packets cover others. Use the independent views to check the count.

In /workspace/catalog, P01 through P29 are all possible SKUs. Each sheet shows three sample packages of the same SKU in other transactions, one centered in each third. A sliver of a neighboring item can appear in a crop. The samples illustrate appearance and are not to scale. Count each sealed retail unit as one, regardless of the number of pieces inside.

Write /workspace/answer.json as one UTF-8 JSON object with every basket key B01 through B29 exactly once. No extra keys or whitespace inside key names. Each value must be an array of 29 nonnegative integer counts in P01 through P29 order, including a zero for every absent SKU. Reward is 1 for all counts correct across all baskets and 0 otherwise.
