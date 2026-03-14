"""
Topic-to-URL Search
====================
User types a topic → returns real URLs to scrape.
Default: 5 blogs + 3 YouTube + 2 PubMed per topic.

Strategy:
1. Check expanded fallback library (instant, no internet needed)
2. Try DuckDuckGo search (if internet available)
3. Fuzzy-match to closest fallback topic
"""

import re, time
from urllib.parse import quote_plus

DDG_AVAILABLE = False
try:
    from ddgs import DDGS
    DDG_AVAILABLE = True
except ImportError:
    try:
        from duckduckgo_search import DDGS
        DDG_AVAILABLE = True
    except ImportError:
        pass

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

TRUSTED_BLOG_DOMAINS = [
    "towardsdatascience.com", "machinelearningmastery.com",
    "healthline.com", "webmd.com", "mayoclinic.org", "harvard.edu",
    "mit.edu", "openai.com", "deepmind.com", "distill.pub",
    "verywellmind.com", "verywellhealth.com", "verywellfit.com",
    "medicalnewstoday.com", "nih.gov", "who.int", "ibm.com",
    "nationalgeographic.com", "scientificamerican.com",
    "theatlantic.com", "techcrunch.com", "arxiv.org",
    "kdnuggets.com", "analyticsvidhya.com", "datacamp.com",
]

HARD_BLOCKED = [
    "medium.com", "substack.com", "bloomberg.com", "wsj.com",
    "nytimes.com", "ft.com", "economist.com", "technologyreview.com",
    "forbes.com", "businessinsider.com", "insider.com",
]

BLOCKED_DOMAINS = [
    "pinterest", "reddit", "quora", "facebook", "twitter", "instagram",
    "tiktok", "amazon", "ebay", "etsy", "yelp", "tripadvisor",
    "login", "signup", "subscribe", "paywall",
]

FALLBACK_TOPICS = {

    "machine learning": {
        "blogs": [
            "https://machinelearningmastery.com/what-is-machine-learning/",
            "https://towardsdatascience.com/machine-learning-an-introduction-23b84d51e6d0",
            "https://www.ibm.com/topics/machine-learning",
            "https://www.datacamp.com/blog/what-is-machine-learning",
            "https://www.analyticsvidhya.com/blog/2015/06/machine-learning-basics/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=aircAruvnKk",
            "https://www.youtube.com/watch?v=ukzFI9rgwfU",
            "https://www.youtube.com/watch?v=9gBC9R-msAk",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/33390085/",
            "https://pubmed.ncbi.nlm.nih.gov/28552279/",
        ],
    },
    "deep learning": {
        "blogs": [
            "https://machinelearningmastery.com/what-is-deep-learning/",
            "https://towardsdatascience.com/an-introduction-to-deep-learning-af63448c122c",
            "https://www.ibm.com/topics/deep-learning",
            "https://www.datacamp.com/blog/what-is-deep-learning",
            "https://www.analyticsvidhya.com/blog/2021/11/an-introduction-to-deep-learning/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=6M5VXKLf4D4",
            "https://www.youtube.com/watch?v=aircAruvnKk",
            "https://www.youtube.com/watch?v=CS4cs9xVecg",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/28552279/",
            "https://pubmed.ncbi.nlm.nih.gov/31839055/",
        ],
    },
    "neural networks": {
        "blogs": [
            "https://machinelearningmastery.com/neural-networks-crash-course/",
            "https://www.ibm.com/topics/neural-networks",
            "https://towardsdatascience.com/how-to-build-a-neural-network-from-scratch-9c88535bf8e9",
            "https://www.datacamp.com/blog/what-are-neural-networks",
            "https://www.analyticsvidhya.com/blog/2022/01/introduction-to-neural-networks/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=aircAruvnKk",
            "https://www.youtube.com/watch?v=ILsA4nyG7I0",
            "https://www.youtube.com/watch?v=bfmFfD2RIcg",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/31839055/",
            "https://pubmed.ncbi.nlm.nih.gov/33007563/",
        ],
    },
    "natural language processing": {
        "blogs": [
            "https://machinelearningmastery.com/natural-language-processing/",
            "https://towardsdatascience.com/your-guide-to-natural-language-processing-nlp-48ea2511f6e1",
            "https://www.ibm.com/topics/natural-language-processing",
            "https://www.datacamp.com/blog/what-is-natural-language-processing",
            "https://www.analyticsvidhya.com/blog/2022/01/roadmap-to-master-nlp-in-2022/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=CMrHM8a3hqw",
            "https://www.youtube.com/watch?v=d4gGtcobq8M",
            "https://www.youtube.com/watch?v=X2vAabgKiuM",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/33830851/",
            "https://pubmed.ncbi.nlm.nih.gov/37019450/",
        ],
    },
    "large language models": {
        "blogs": [
            "https://machinelearningmastery.com/what-are-large-language-models/",
            "https://towardsdatascience.com/a-beginners-guide-to-llms-6bcbaab4d25f",
            "https://www.ibm.com/topics/large-language-models",
            "https://www.datacamp.com/blog/what-is-a-large-language-model-llm",
            "https://www.analyticsvidhya.com/blog/2023/03/an-introduction-to-large-language-models-llms/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=5sLYAQS9sWQ",
            "https://www.youtube.com/watch?v=zjkBMFhNj_g",
            "https://www.youtube.com/watch?v=osKyvYJ3PRM",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/37019450/",
            "https://pubmed.ncbi.nlm.nih.gov/38294745/",
        ],
    },
    "computer vision": {
        "blogs": [
            "https://machinelearningmastery.com/what-is-computer-vision/",
            "https://towardsdatascience.com/everything-you-ever-wanted-to-know-about-computer-vision-here-s-a-look-why-it-s-so-awesome-e8a58dfb641e",
            "https://www.ibm.com/topics/computer-vision",
            "https://www.datacamp.com/blog/what-is-computer-vision",
            "https://www.analyticsvidhya.com/blog/2021/06/an-introduction-to-computer-vision/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=OcycT1Jwsns",
            "https://www.youtube.com/watch?v=2S4nn7S8Hk4",
            "https://www.youtube.com/watch?v=zfiSAzpy9NM",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/33007563/",
            "https://pubmed.ncbi.nlm.nih.gov/34648021/",
        ],
    },
    "reinforcement learning": {
        "blogs": [
            "https://machinelearningmastery.com/what-is-reinforcement-learning/",
            "https://towardsdatascience.com/reinforcement-learning-101-e24b50e1d292",
            "https://www.ibm.com/topics/reinforcement-learning",
            "https://www.datacamp.com/blog/what-is-reinforcement-learning",
            "https://www.analyticsvidhya.com/blog/2021/02/introduction-to-reinforcement-learning-for-beginners/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=2pWv7GOvuf0",
            "https://www.youtube.com/watch?v=nIgIv4IfJ6s",
            "https://www.youtube.com/watch?v=JgvyzIkgxF0",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/34648021/",
            "https://pubmed.ncbi.nlm.nih.gov/33390085/",
        ],
    },
    "data science": {
        "blogs": [
            "https://towardsdatascience.com/introduction-to-data-science-a-beginner-guide-to-data-science-8360d6e2e8b2",
            "https://www.ibm.com/topics/data-science",
            "https://www.datacamp.com/blog/what-is-data-science",
            "https://www.analyticsvidhya.com/blog/2021/06/data-science-roadmap-for-beginners/",
            "https://machinelearningmastery.com/what-is-data-science/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=X3paOmcrTjQ",
            "https://www.youtube.com/watch?v=ua-CiDNNj30",
            "https://www.youtube.com/watch?v=RBSUwFGa6Fk",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/30175272/",
            "https://pubmed.ncbi.nlm.nih.gov/33390085/",
        ],
    },
    "python": {
        "blogs": [
            "https://machinelearningmastery.com/a-gentle-introduction-to-python-a-tour-of-the-language/",
            "https://towardsdatascience.com/learn-python-for-data-science-the-fundamentals-explained-4b0f17e6d15e",
            "https://www.datacamp.com/blog/python-basics",
            "https://www.analyticsvidhya.com/blog/2016/01/complete-tutorial-learn-data-science-python-scratch-2/",
            "https://www.ibm.com/topics/python",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=_uQrJ0TkZlc",
            "https://www.youtube.com/watch?v=rfscVS0vtbw",
            "https://www.youtube.com/watch?v=kqtD5dpn9C8",
        ],
        "pubmed": [],
    },
    "artificial intelligence": {
        "blogs": [
            "https://www.ibm.com/topics/artificial-intelligence",
            "https://towardsdatascience.com/what-is-artificial-intelligence-6fb48f8e5b3c",
            "https://machinelearningmastery.com/what-is-artificial-intelligence/",
            "https://www.datacamp.com/blog/what-is-ai",
            "https://www.analyticsvidhya.com/blog/2021/06/artificial-intelligence-a-beginners-guide/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=ad79nYk2keg",
            "https://www.youtube.com/watch?v=mJeNghZXtMo",
            "https://www.youtube.com/watch?v=kWmX3pd1f10",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/34388386/",
            "https://pubmed.ncbi.nlm.nih.gov/33390085/",
        ],
    },
    "blockchain": {
        "blogs": [
            "https://www.ibm.com/topics/blockchain",
            "https://towardsdatascience.com/the-science-behind-blockchain-explained-with-visuals-6e3db2f08f77",
            "https://www.datacamp.com/blog/what-is-blockchain",
            "https://www.analyticsvidhya.com/blog/2022/07/a-complete-guide-to-blockchain/",
            "https://machinelearningmastery.com/blockchain-technology/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=SSo_EIwHSd4",
            "https://www.youtube.com/watch?v=bBC-nXj3Ng4",
            "https://www.youtube.com/watch?v=yubzJw0uiE4",
        ],
        "pubmed": [],
    },
    "quantum computing": {
        "blogs": [
            "https://towardsdatascience.com/quantum-computing-explained-for-everyone-2e05c54ccd6d",
            "https://www.ibm.com/topics/quantum-computing",
            "https://www.datacamp.com/blog/what-is-quantum-computing",
            "https://www.analyticsvidhya.com/blog/2021/09/a-brief-introduction-to-quantum-computing/",
            "https://machinelearningmastery.com/quantum-computing/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=JhHMJCUmq28",
            "https://www.youtube.com/watch?v=QuR969uMICM",
            "https://www.youtube.com/watch?v=lvTqbM5Dq4Q",
        ],
        "pubmed": [],
    },
    "claude ai": {
        "blogs": [
            "https://www.anthropic.com/claude",
            "https://towardsdatascience.com/anthropic-claude-vs-chatgpt-key-differences-6b7fe54c9a3f",
            "https://www.datacamp.com/blog/what-is-claude",
            "https://www.analyticsvidhya.com/blog/2023/07/anthropics-claude-2-a-comprehensive-guide/",
            "https://www.ibm.com/topics/claude-ai",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=AIqSD67kTvk",
            "https://www.youtube.com/watch?v=2iA4kBOaIFE",
            "https://www.youtube.com/watch?v=XrFUuBNUYlk",
        ],
        "pubmed": [],
    },

    "machine learning engineer": {
        "blogs": [
            "https://machinelearningmastery.com/what-is-a-machine-learning-engineer/",
            "https://towardsdatascience.com/how-to-become-a-machine-learning-engineer-ce81821a025f",
            "https://www.ibm.com/topics/machine-learning-engineer",
            "https://www.datacamp.com/blog/how-to-become-a-machine-learning-engineer",
            "https://www.analyticsvidhya.com/blog/2021/11/how-to-become-a-machine-learning-engineer/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=IpGxLWOIZy4",
            "https://www.youtube.com/watch?v=J6zGSJqoB4s",
            "https://www.youtube.com/watch?v=ukzFI9rgwfU",
        ],
        "pubmed": [],
    },
    "get job ai": {
        "blogs": [
            "https://machinelearningmastery.com/what-is-a-machine-learning-engineer/",
            "https://towardsdatascience.com/how-to-become-a-machine-learning-engineer-ce81821a025f",
            "https://towardsdatascience.com/how-to-get-a-job-as-a-data-scientist-f417078fe13e",
            "https://www.datacamp.com/blog/how-to-become-a-machine-learning-engineer",
            "https://www.analyticsvidhya.com/blog/2021/11/how-to-become-a-machine-learning-engineer/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=IpGxLWOIZy4",
            "https://www.youtube.com/watch?v=J6zGSJqoB4s",
            "https://www.youtube.com/watch?v=X3paOmcrTjQ",
        ],
        "pubmed": [],
    },
    "data scientist career": {
        "blogs": [
            "https://towardsdatascience.com/how-to-get-a-job-as-a-data-scientist-f417078fe13e",
            "https://machinelearningmastery.com/what-is-a-data-scientist/",
            "https://www.ibm.com/topics/data-scientist",
            "https://www.datacamp.com/blog/how-to-become-a-data-scientist",
            "https://www.analyticsvidhya.com/blog/2022/01/how-to-become-a-data-scientist-in-2022/",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=X3paOmcrTjQ",
            "https://www.youtube.com/watch?v=IpGxLWOIZy4",
            "https://www.youtube.com/watch?v=ua-CiDNNj30",
        ],
        "pubmed": [],
    },

    "meditation": {
        "blogs": [
            "https://www.healthline.com/nutrition/12-benefits-of-meditation",
            "https://www.verywellmind.com/what-is-meditation-2795927",
            "https://www.mayoclinic.org/tests-procedures/meditation/in-depth/meditation/art-20045858",
            "https://www.medicalnewstoday.com/articles/320392",
            "https://www.webmd.com/balance/what-is-meditation",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=inpok4MKVLM",
            "https://www.youtube.com/watch?v=o-kMJBWk9E0",
            "https://www.youtube.com/watch?v=ZToicYcHIOU",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/26799456/",
            "https://pubmed.ncbi.nlm.nih.gov/27044506/",
        ],
    },
    "exercise": {
        "blogs": [
            "https://www.healthline.com/nutrition/10-benefits-of-exercise",
            "https://www.mayoclinic.org/healthy-lifestyle/fitness/in-depth/exercise/art-20048389",
            "https://www.verywellfit.com/top-reasons-to-exercise-regularly-1231477",
            "https://www.webmd.com/fitness-exercise/default.htm",
            "https://www.medicalnewstoday.com/articles/153390",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=sMDMBMIQaOM",
            "https://www.youtube.com/watch?v=Lbfzm4nNFpg",
            "https://www.youtube.com/watch?v=5F4vg7o0HiI",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/28507196/",
            "https://pubmed.ncbi.nlm.nih.gov/29073412/",
        ],
    },
    "mental health": {
        "blogs": [
            "https://www.healthline.com/health/mental-health",
            "https://www.verywellmind.com/what-is-mental-health-2330755",
            "https://www.mayoclinic.org/healthy-lifestyle/adult-health/in-depth/mental-health/art-20044098",
            "https://www.webmd.com/mental-health/default.htm",
            "https://www.medicalnewstoday.com/articles/154543",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=rkZl2gsLUp4",
            "https://www.youtube.com/watch?v=3QIfkeA6HBY",
            "https://www.youtube.com/watch?v=DxIDKZHW3-E",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/28727696/",
            "https://pubmed.ncbi.nlm.nih.gov/30078990/",
        ],
    },
    "sleep": {
        "blogs": [
            "https://www.healthline.com/nutrition/10-reasons-why-good-sleep-is-important",
            "https://www.mayoclinic.org/healthy-lifestyle/adult-health/in-depth/sleep/art-20048379",
            "https://www.verywellhealth.com/why-sleep-is-important-8421103",
            "https://www.webmd.com/sleep-disorders/default.htm",
            "https://www.medicalnewstoday.com/articles/247927",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=5MuIMqhT8oU",
            "https://www.youtube.com/watch?v=nm1TxQj9IsQ",
            "https://www.youtube.com/watch?v=36m1o-tM05g",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/29073412/",
            "https://pubmed.ncbi.nlm.nih.gov/28507196/",
        ],
    },
    "nutrition": {
        "blogs": [
            "https://www.healthline.com/nutrition/healthy-eating-for-beginners",
            "https://www.mayoclinic.org/healthy-lifestyle/nutrition-and-healthy-eating/basics/nutrition-basics/hlv-20049477",
            "https://www.medicalnewstoday.com/articles/160774",
            "https://www.webmd.com/diet/default.htm",
            "https://www.verywellfit.com/nutrition-4157077",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=fqhYBTg73fw",
            "https://www.youtube.com/watch?v=9aAolLMF4NY",
            "https://www.youtube.com/watch?v=rxjgBPEcMRI",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/28765272/",
            "https://pubmed.ncbi.nlm.nih.gov/31300334/",
        ],
    },
    "diabetes": {
        "blogs": [
            "https://www.healthline.com/health/diabetes",
            "https://www.mayoclinic.org/diseases-conditions/diabetes/symptoms-causes/syc-20371444",
            "https://www.webmd.com/diabetes/default.htm",
            "https://www.medicalnewstoday.com/articles/323627",
            "https://www.verywellhealth.com/diabetes-4014663",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=wZAjVQWbMlE",
            "https://www.youtube.com/watch?v=X9ivBRCFyWE",
            "https://www.youtube.com/watch?v=lPEMUDiSYHQ",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/27697386/",
            "https://pubmed.ncbi.nlm.nih.gov/31300334/",
        ],
    },
    "cancer": {
        "blogs": [
            "https://www.healthline.com/health/cancer",
            "https://www.mayoclinic.org/diseases-conditions/cancer/symptoms-causes/syc-20370588",
            "https://www.medicalnewstoday.com/articles/323648",
            "https://www.webmd.com/cancer/default.htm",
            "https://www.verywellhealth.com/cancer-4014689",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=LEpTTolebqo",
            "https://www.youtube.com/watch?v=lqUMWXrJDGg",
            "https://www.youtube.com/watch?v=3mEfPa2JkBs",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/35263463/",
            "https://pubmed.ncbi.nlm.nih.gov/33390085/",
        ],
    },
    "anxiety": {
        "blogs": [
            "https://www.healthline.com/health/anxiety",
            "https://www.verywellmind.com/everything-you-need-to-know-about-anxiety-3542934",
            "https://www.mayoclinic.org/diseases-conditions/anxiety/symptoms-causes/syc-20350961",
            "https://www.webmd.com/anxiety-panic/default.htm",
            "https://www.medicalnewstoday.com/articles/323454",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=WWloIAQpMcQ",
            "https://www.youtube.com/watch?v=ZidGozDhOjg",
            "https://www.youtube.com/watch?v=tXu3S3pBBaY",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/28654462/",
            "https://pubmed.ncbi.nlm.nih.gov/30078990/",
        ],
    },
    "depression": {
        "blogs": [
            "https://www.healthline.com/health/depression",
            "https://www.mayoclinic.org/diseases-conditions/depression/symptoms-causes/syc-20356007",
            "https://www.verywellmind.com/what-is-depression-1066917",
            "https://www.webmd.com/depression/default.htm",
            "https://www.medicalnewstoday.com/articles/8933",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=XiCrniLQGYc",
            "https://www.youtube.com/watch?v=z-IR48Mb3W0",
            "https://www.youtube.com/watch?v=H0-y6BXGC_4",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/30078990/",
            "https://pubmed.ncbi.nlm.nih.gov/28654462/",
        ],
    },
    "yoga": {
        "blogs": [
            "https://www.healthline.com/nutrition/13-benefits-of-yoga",
            "https://www.verywellfit.com/the-benefits-of-yoga-5084722",
            "https://www.mayoclinic.org/healthy-lifestyle/stress-management/in-depth/yoga/art-20044733",
            "https://www.medicalnewstoday.com/articles/286745",
            "https://www.webmd.com/balance/guide/the-health-benefits-of-yoga",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=v7AYKMP6rOE",
            "https://www.youtube.com/watch?v=oBu-pQG6sTY",
            "https://www.youtube.com/watch?v=149Iac5fmoE",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/27044506/",
            "https://pubmed.ncbi.nlm.nih.gov/26799456/",
        ],
    },
    "intermittent fasting": {
        "blogs": [
            "https://www.healthline.com/nutrition/intermittent-fasting-guide",
            "https://www.medicalnewstoday.com/articles/325353",
            "https://www.verywellfit.com/intermittent-fasting-explained-4174394",
            "https://www.mayoclinic.org/healthy-lifestyle/nutrition-and-healthy-eating/expert-answers/intermittent-fasting/faq-20441303",
            "https://www.webmd.com/diet/what-is-intermittent-fasting",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=LLVf3d0rqqY",
            "https://www.youtube.com/watch?v=9tRohh0gErM",
            "https://www.youtube.com/watch?v=utR6RFvU1WQ",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/31300334/",
            "https://pubmed.ncbi.nlm.nih.gov/28765272/",
        ],
    },
    "covid": {
        "blogs": [
            "https://www.healthline.com/health/coronavirus-covid-19",
            "https://www.mayoclinic.org/diseases-conditions/coronavirus/symptoms-causes/syc-20479963",
            "https://www.webmd.com/covid/default.htm",
            "https://www.medicalnewstoday.com/articles/covid-19",
            "https://www.verywellhealth.com/covid-19-4846764",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=BtN-goy9VOY",
            "https://www.youtube.com/watch?v=D9tTi-CDjDU",
            "https://www.youtube.com/watch?v=pwm9fCeKaqw",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/32109013/",
            "https://pubmed.ncbi.nlm.nih.gov/35263463/",
        ],
    },

    "climate change": {
        "blogs": [
            "https://www.nationalgeographic.com/environment/article/climate-change-overview",
            "https://www.healthline.com/health/climate-change",
            "https://www.medicalnewstoday.com/articles/climate-change",
            "https://www.scientificamerican.com/climate/",
            "https://www.mayoclinic.org/healthy-lifestyle/adult-health/in-depth/climate-change/art-20568533",
        ],
        "youtube": [
            "https://www.youtube.com/watch?v=G4H1N_yXBiA",
            "https://www.youtube.com/watch?v=ifrHogDujXw",
            "https://www.youtube.com/watch?v=EhAemz1v7dQ",
        ],
        "pubmed": [
            "https://pubmed.ncbi.nlm.nih.gov/28910801/",
            "https://pubmed.ncbi.nlm.nih.gov/35263463/",
        ],
    },
}


def search_topic(topic: str, n_blogs=5, n_youtube=3, n_pubmed=2) -> dict:
    topic_clean = topic.strip().lower()
    print(f"\n  🔍 Searching for: \"{topic}\"")

    for key in FALLBACK_TOPICS:
        if key in topic_clean or topic_clean in key:
            print(f"  ✓ Found in topic library: {key}")
            result = FALLBACK_TOPICS[key]
            return {
                "topic": topic,
                "blogs":   result["blogs"][:n_blogs],
                "youtube": result["youtube"][:n_youtube],
                "pubmed":  result["pubmed"][:n_pubmed],
            }

    if DDG_AVAILABLE:
        print(f"  🌐 Searching web via DuckDuckGo...")
        blogs   = _ddg_blogs(topic_clean, n_blogs)
        youtube = _ddg_youtube(topic_clean, n_youtube)
        pubmed  = _pubmed_api(topic_clean, n_pubmed)

        if blogs or youtube or pubmed:
            print(f"  ✓ Found: {len(blogs)} blogs, {len(youtube)} YouTube, {len(pubmed)} PubMed")
            return {"topic": topic, "blogs": blogs, "youtube": youtube, "pubmed": pubmed}
        print(f"  ⚠ Web search returned nothing — using fuzzy fallback")
    else:
        print(f"  ℹ ddgs library not installed — using fallback library")
        print(f"    Run: pip install ddgs")

    closest = _fuzzy_match(topic_clean)
    print(f"  ✓ Using closest match: \"{closest}\"")
    result = FALLBACK_TOPICS[closest]
    return {
        "topic": topic,
        "blogs":   result["blogs"][:n_blogs],
        "youtube": result["youtube"][:n_youtube],
        "pubmed":  result["pubmed"][:n_pubmed],
    }


def _ddg_blogs(topic: str, n: int) -> list:
    try:
        collected = []
        trusted_sites = " OR ".join(f"site:{d}" for d in TRUSTED_BLOG_DOMAINS[:8])
        queries = [
            f"{topic} {trusted_sites}",
            f"{topic} guide tutorial",
            f"{topic}",
        ]
        for query in queries:
            if len(collected) >= n * 2:
                break
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=n * 4))
            for r in results:
                url = r.get("href", "")
                if _is_good_blog_url(url) and url not in collected:
                    collected.append(url)
            time.sleep(0.4)
        return collected[:n]
    except Exception as e:
        print(f"  ⚠ DDG blog search error: {e}")
        return []


def _ddg_youtube(topic: str, n: int) -> list:
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(f"{topic} explained youtube", max_results=n * 4))
        urls = [r.get("href","") for r in results if "youtube.com/watch?v=" in r.get("href","")]
        if len(urls) < n:
            try:
                with DDGS() as ddgs:
                    vids = list(ddgs.videos(topic, max_results=n * 2))
                for v in vids:
                    url = v.get("content","")
                    if "youtube.com/watch?v=" in url and url not in urls:
                        urls.append(url)
            except Exception:
                pass
        time.sleep(0.5)
        return list(dict.fromkeys(urls))[:n]
    except Exception as e:
        print(f"  ⚠ DDG YouTube search error: {e}")
        return []


def _pubmed_api(topic: str, n: int) -> list:
    if not REQUESTS_AVAILABLE:
        return []
    try:
        url = (
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
            f"?db=pubmed&term={quote_plus(topic)}&retmax={n*2}&sort=relevance&retmode=json"
        )
        r = requests.get(url, timeout=10, headers={"User-Agent": "DataScraper/1.0"})
        r.raise_for_status()
        ids = r.json().get("esearchresult", {}).get("idlist", [])
        time.sleep(0.3)
        return [f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" for pmid in ids[:n]]
    except Exception as e:
        print(f"  ⚠ PubMed API error: {e}")
        return []


def _is_good_blog_url(url: str) -> bool:
    if not url or not url.startswith("http"):
        return False
    if "youtube.com" in url or "pubmed" in url:
        return False
    url_lower = url.lower()
    if any(blocked in url_lower for blocked in HARD_BLOCKED):
        return False
    if any(bad in url_lower for bad in BLOCKED_DOMAINS):
        return False
    path = url.split("//")[-1].split("/", 1)
    return len(path) > 1 and len(path[1]) > 3


def _fuzzy_match(topic: str) -> str:
    topic_lower = topic.lower()
    topic_words = set(topic_lower.split())
    best_key, best_score = "machine learning", 0
    for key in FALLBACK_TOPICS:
        key_words = set(key.split())
        substring_bonus = 0.5 if key in topic_lower else 0
        jaccard = len(topic_words & key_words) / max(len(topic_words | key_words), 1)
        score = jaccard + substring_bonus
        if score > best_score:
            best_score = score
            best_key = key
    return best_key
