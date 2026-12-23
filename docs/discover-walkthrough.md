# Find work with Discover

Open [Discover](http://127.0.0.1:3000/discover) while the local app is running. If you already see results, skip to [choosing a result](#3-choose-a-result). You can find companies here without typing any website addresses.

## 1. Describe the work you want

Open [Target profile](http://127.0.0.1:3000/prospects#target) and choose **Set target profile** or **Edit target profile**. Start with a service. The other fields help narrow the search.

| Field | What it means | Example |
| --- | --- | --- |
| Service | What can someone hire you to do? | E-commerce testing |
| Region | Where do you want to look? | GB for the United Kingdom |
| Industry | What kind of business do you want to work with? | Retail |
| Buyer role | Who might decide to hire you? | Head of QA, the person responsible for quality checks |
| Use cases | What specific problem can you help with? | `checkout_regression` means checking that checkout still works after a change |

Select **Save target**. Leave **Required domains** and **Required technologies** empty unless you want to exclude listings missing those terms. Changing your saved target makes previous reviews historical. To try a wider search once, use **All regions** in Discover.

## 2. Add your work to Portfolio if you have it

[Portfolio](http://127.0.0.1:3000/portfolio) is where you describe what you can do. **Service** describes something you offer. **Case study** describes a project you actually completed. **Seller** means you or the business offering the service.

You can start with a short Markdown file. Replace the bracketed text with accurate information you have permission to share.

```markdown
# [Name of your service]

I help [type of customer] with [specific problem].
I use [method or tools] to check [what you check].
The customer receives [what you deliver].
```

Choose **Upload for review**. An authorized reviewer can select the paragraphs suitable for external use, set the markets and labels, and choose **Approve selected passages**. Use the same spelling for a use case in both Portfolio and Target profile. Discover can match individual words even when the labels differ. Later reviews require a matching label.

## 3. Choose a result

| Tab | What you found | What to do |
| --- | --- | --- |
| [Remote jobs](http://127.0.0.1:3000/discover?mode=job) | A company advertising a role | Select **View job** and check where the employer allows you to work from. |
| [Freelance projects](http://127.0.0.1:3000/discover?mode=project) | A fixed-price project, hourly assignment or contract role | Select **View project** to read the scope, budget and deadline. |
| [Potential clients](http://127.0.0.1:3000/discover?mode=client) | Companies in your market or buyers advertising a contract | Open **Company profile** or **View notice**. Choose **Add to Prospects** to save one company's website for research. |

A **prospect** is a possible future customer. A retailer might appear because your profile mentions retail. That alone says nothing about whether it needs testing. Check its website for an actual request or recent change before deciding whether to approach it. The company website field on Prospects lets you add a company you already know.

The **Target** and **Portfolio** labels show words shared with a listing. Select a portfolio label to see the matching paragraph. Discover checks public listings when you open it and every 15 minutes while visible. The directory updates hourly. Some projects have no listed location. The app never applies for work or contacts anyone automatically.
