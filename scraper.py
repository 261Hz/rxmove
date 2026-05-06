import requests
from bs4 import BeautifulSoup

def scrape_page(url, output_file):
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    for tag in soup(['nav', 'header', 'footer', 'script', 'style']):
        tag.decompose()
    text = soup.get_text(separator='\n', strip=True)
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(text)
    print(f"saved {output_file}")

sources = {
    "corpus/cdc_adults.txt": "https://www.cdc.gov/physical-activity-basics/guidelines/adults.html",
    "corpus/cdc_diabetes.txt": "https://www.cdc.gov/diabetes/living-with/physical-activity.html",
    "corpus/nhlbi_heart.txt": "https://www.nhlbi.nih.gov/health/heart-healthy-living/physical-activity",
    "corpus/ada_exercise.txt": "https://diabetes.org/health-wellness/fitness/getting-started-safely",
    "corpus/aha_recs.txt": "https://www.heart.org/en/healthy-living/fitness/fitness-basics/aha-recs-for-physical-activity-in-adults",
    "corpus/medlineplus.txt": "https://medlineplus.gov/benefitsofexercise.html",
    "corpus/cdc_bmi.txt": "https://www.cdc.gov/bmi/adult-calculator/index.html",
    "corpus/cleveland_hypertension.txt": "https://my.clevelandclinic.org/health/diseases/24666-isolated-systolic-hypertension",
    "corpus/cleveland_rpe.txt": "https://my.clevelandclinic.org/health/articles/17450-rated-perceived-exertion-rpe-scale",
}

for output_file, url in sources.items():
    scrape_page(url, output_file)
