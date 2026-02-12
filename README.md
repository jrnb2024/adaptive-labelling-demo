# Adaptive Labelling Demo

Interactive Streamlit demo that walks through the adaptive fashion labelling workflow step by step.

## What is this?

This demo shows how an AI-powered labelling system improves over time through human-in-the-loop corrections. Walk through 6 stages:

1. **Brand Onboarding** - Select a fashion brand and explore their product catalogue
2. **VLM Baseline** - See how the AI (Vision Language Model) labels products on its first attempt
3. **Category Review** - Correct any miscategorised products (simulating a stylist's review)
4. **Attribute Review** - Review and correct product attributes by confidence level
5. **Incremental Batches** - Watch the review rate drop as the system learns from corrections
6. **Summary & Insights** - View improvement curves and the system's learned rules

## Key Results

Using real fashion product data (803 products across 5 brands):
- **F1 Score**: 67.9% to 95.8% (+27.9pp improvement)
- **Review Rate**: 100% down to 5% (95% of products auto-approved)
- **Overlay Rules**: 11 reusable correction rules generated automatically

## Run Locally

```bash
pip install -r requirements.txt
streamlit run adaptive_poc/demo/app.py
```

## Deploy on Streamlit Cloud

1. Fork this repo
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub and select this repo
4. Set the main file path to: `adaptive_poc/demo/app.py`
5. Deploy

## Architecture

The demo uses cached VLM predictions (zero API cost) and simulates the adaptive labelling workflow:

- **Gates**: Category validation, attribute validation, conflict detection
- **Overlays**: Learned correction rules that auto-apply to new products
- **Review Queue**: Priority-sorted list of products needing human review
- **Scoring Engine**: Tracks F1, precision, recall, and review rate across passes

## Data

- 803 products across 5 fashion brands (Ann Taylor, Country Road, Glassons, Jaked, Loft)
- Ground truth labels from professional fashion stylists
- Cached VLM predictions from Claude Sonnet
- 126-category ontology with ~85 attributes
