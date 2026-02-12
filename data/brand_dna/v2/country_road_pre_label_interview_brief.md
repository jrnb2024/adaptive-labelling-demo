# Pre-Label Interview Brief: Country Road

**Version**: 2.0-pre
**Generated**: 2026-01-26T16:40:39.980417
**Purpose**: Establish brand-specific labeling conventions BEFORE any labeling is done

---

## Important Note

This interview brief is generated from **unlabelled product data only**.
Questions are based on observable patterns in product titles and descriptions,
NOT on existing labels or attribute distributions.

---

## Brand Overview (Auto-Detected)

- **Total Products**: 12,205
- **Primary Department**: Female
- **Price Tier**: Mid-Market
- **Inferred Positioning**: Mid-market fashion retailer

### Sizing Ranges Detected
- **Petite**: Yes
- **Plus/Curvy**: No
- **Maternity**: No

### Top Categories

- Apparel & Accessories > Clothing > Shirts & Tops: 31.9%
- Apparel & Accessories > Clothing > Pants: 9.3%
- Apparel & Accessories > Shoes: 9.1%
- Apparel & Accessories > Clothing > Shorts: 6.7%
- Apparel & Accessories > Clothing > Dresses: 5.1%
- Apparel & Accessories > Clothing > Baby & Toddler Clothing > Baby & Toddler Tops: 4.9%
- Apparel & Accessories > Clothing > Baby & Toddler Clothing > Baby & Toddler Bottoms: 3.2%
- Apparel & Accessories > Clothing > Baby & Toddler Clothing > Baby & Toddler Sleepwear: 2.6%
- Apparel & Accessories > Clothing > Outerwear > Coats & Jackets: 2.0%
- Apparel & Accessories > Clothing > Underwear & Socks > Socks: 1.7%

---

## Title Keyword Analysis

We found these keywords in your product titles. These will be used
to inform labeling decisions. Please confirm or correct our interpretations.

### Sleeve Style Keywords

| Keyword | Our Interpretation | Confidence | Action |
|---------|-------------------|------------|--------|
| puff sleeve | Puffed | 95% | commit |
| flutter sleeve | Flutter/Angel | 85% | commit |

### Fit Keywords

| Keyword | Our Interpretation | Confidence | Action |
|---------|-------------------|------------|--------|
| relaxed fit | Loose | 85% | commit |
| relaxed | Loose | 70% | boost |
| tailored fit | Tailored/Fitted | 85% | commit |
| tailored | Tailored/Fitted | 70% | boost |
| fitted | Tailored/Fitted | 70% | boost |
| slim fit | Slim Fit | 85% | commit |
| oversized | Loose | 80% | boost |
| boxy | Straight Cut | 75% | boost |

### Length Keywords

| Keyword | Our Interpretation | Confidence | Action |
|---------|-------------------|------------|--------|
| midi | Midi | 90% | commit |
| maxi | Maxi | 90% | commit |
| mini | Mini | 90% | commit |
| cropped | Cropped | 85% | commit |

### Neckline Keywords

| Keyword | Our Interpretation | Confidence | Action |
|---------|-------------------|------------|--------|
| v-neck | V-neck | 90% | commit |
| crew neck | Crew | 90% | commit |
| scoop neck | Scoop | 90% | commit |
| high neck | High | 85% | commit |
| off shoulder | Off the Shoulder | 90% | commit |
| strapless | Strapless | 90% | commit |
| halter | Halter | 85% | commit |

### Style Keywords

| Keyword | Our Interpretation | Confidence | Action |
|---------|-------------------|------------|--------|
| wrap | Wrap | 80% | boost |
| shift | Shift | 85% | commit |
| a-line | A-line | 85% | commit |
| pencil | Pencil | 85% | commit |
| fit and flare | Fit & Flare | 85% | commit |

---

## Interview Questions

*These questions must be answered before labeling can begin accurately.*

### CRITICAL: Trust Hierarchy

**Q1.** When visual appearance, product title, and description disagree about an
attribute value, what is your trust hierarchy?

Current assumption: `title > description > visual`

- [ ] Title > Description > Visual (if title says 'puff sleeve', use Puffed regardless of visual)
- [ ] Description > Title > Visual (structured description fields are authoritative)
- [ ] Visual > Title > Description (what we see in the image is truth)
- [ ] It depends on the attribute (please specify per attribute)

**Notes**: _______________________

---

### Sleeve Style Questions

We found these sleeve keywords in your titles: **puff sleeve, flutter sleeve**

**Q2.** Should we always use the title's sleeve term for labeling?

- [ ] Yes - if title says 'Puff Sleeve', label as Puffed regardless of visual
- [ ] No - visual construction takes precedence over naming
- [ ] It depends on the specific term (please list exceptions)

**Q3.** How do you distinguish between Balloon and Puffed sleeves?

- [ ] Length: Balloon = long sleeve with volume, Puffed = short sleeve with volume
- [ ] Volume location: Balloon = volume throughout, Puffed = volume at shoulder only
- [ ] Product naming: whatever the title says
- [ ] Other (please describe): _______________________

---

### Fit Questions

We found these fit keywords in your titles: **relaxed fit, relaxed, tailored fit, tailored, fitted, slim fit, oversized, boxy**

**Q4.** Please define your fit terms:

- **Relaxed**: _______________________
- **Tailored**: _______________________
- **Fitted**: _______________________
- **Oversized**: _______________________

**Q5.** When a title says 'Relaxed Fit', should we label as 'Loose' or something else?

- [ ] Map to 'Loose' in our ontology
- [ ] Map to 'Standard' in our ontology
- [ ] Create a specific mapping (please specify): _______________________

---

### Neckline Questions

**Q6.** How do you distinguish between Crew and Round necklines?

- [ ] Crew sits at base of neck; Round is slightly lower/more open
- [ ] We use them interchangeably
- [ ] Crew is for knits; Round is for wovens
- [ ] Other: _______________________

---

### Category-Specific Rules

**Q7.** Do different categories have different labeling conventions?

For example, does 'Relaxed' mean something different for Tops vs Bottoms?

- [ ] Labels are consistent across all categories
- [ ] Some attributes vary by category (please specify)
- [ ] Each category has its own conventions (please provide details)

---

### Petite Range Questions

**Q8.** Are Petite products labeled the same as regular sizes?

- [ ] Yes - same labels, just different measurements
- [ ] No - some attributes differ (please specify)

---

## Post-Interview Actions

After completing this interview:

1. [ ] Update `pre_label_brand_dna.json` with confirmed answers
2. [ ] Create attribute mapping rules based on responses
3. [ ] Proceed to initial labeling run
4. [ ] After labeling, run post-label calibrator for calibration data

---

*Generated by Brand DNA v2 Pre-Label Analyzer*
*This analysis uses UNLABELLED data only - no circularity*