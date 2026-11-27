# Silo Link Topology & Internal Linking Standards

This rule governs the internal linking architecture of `hvac-portal`, ensuring structured topical authority, crawl depth optimization, and seamless conversion funneling from technical articles to commercial product pages.

## 1. Silo Architecture Structure

```
[Category Hub / Root Page]
       ▲
       ├──► [Cluster Guides / Educational Articles] (7 Categories)
       │         ▲                ▲
       │         ▼                ▼
       │    [Model Reviews] ◄──► [Comparisons]
       │         │
       │         ▼ (Commercial Contextual CTA)
       └──► [Product Landing Pages] (72 SKUs under /san-pham/* or root model slug)
```

## 2. Linking Quotas Per Article

Every post in `src/data/post/` must maintain:
- **Minimum Internal Links**: At least **4-6 contextual internal links** total.
- **Cluster Peer Links**: At least **3 links** pointing to articles within the same or closely related category (e.g., `so-sanh` linking to `review` and `kien-thuc`).
- **Product Landing Page Link**: At least **1 contextual link** pointing to the exact product model page (e.g., `[Daikin FTKB25WVMV 1HP](/daikin-ftkb25wvmv-1hp)`).
- **External Authority Citation**: At least **1 link** to an official standard, manufacturer catalog, or government authority (e.g., TCVN, ASHRAE, MOIT Energy Label, Daikin Technical Portal).

## 3. Anchor Text Best Practices

- **Descriptive & Intent-Focused**: Use explicit model names or engineering terms (e.g., "bảng thông số Daikin FTKB35WVMV 1.5HP" or "nguyên lý làm lạnh của màng lọc Streamer").
- **Avoid Generic Anchors**: Strictly forbid anchors such as "tại đây", "xem thêm", "ở link này".
- **Anchor Variance**: Rotate anchor text across different articles targeting the same destination page to avoid over-optimization penalties.

## 4. Commercial CTA Integration

For buying guides, price breakdowns, and teardown reviews, insert the interactive commercial call-to-action:
```astro
import PostCallToAction from '~/components/blog/PostCallToAction.astro';

<PostCallToAction />
```
Place this component before the concluding FAQ section or immediately after the pricing & recommendation table.

Last updated: 2026-09-10
