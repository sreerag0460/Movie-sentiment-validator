from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import re
from selenium.webdriver.common.by import By

from selenium.webdriver.common.keys import Keys

from selenium.webdriver.chrome.options import Options
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# Setup Chrome options
options = Options()
options = Options()
options.add_argument("--headless")        # Run Chrome in headless mode
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) \AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
options.add_argument("--window-size=1920,1080")

# Setup Chrome service
service = Service(ChromeDriverManager().install())

# Initialize WebDriver with options
driver = webdriver.Chrome(service=service, options=options)


from dotenv import load_dotenv
import os
import time
load_dotenv()  # loads environment variables from .env

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY not found in environment variables.")

from openai import OpenAI
import httpx
import ssl
from pathlib import Path

def reviews_for_row(row):
    reviews = []
    for i in range(1, 11):
        col = f"r{i}"
        if col in row and isinstance(row[col], str) and row[col].strip():
            reviews.append((col, row[col].strip()))
    return reviews

def build_context(row):
    plot = (row.get("summary") or "").strip()
    reception = (row.get("critics") or "").strip()
    return f"Plot: {plot}\n\nCritical reception: {reception}".strip()
SYSTEM_PROMPT = (
    "You are a precise, fair movie-review rater. "
    "You must output strict JSON only, no commentary."
)

def make_user_prompt(review_text, context):
    return f"""
Compare the IMDb user review to the film's plot and critical reception (both below).
Return STRICT JSON with fields exactly:
- sentiment: one of ["negative","mixed","positive"]
- justification_score: integer in [0-10]
- reasoning: one concise sentence (≤ 30 words)

REVIEW:
{review_text}

CONTEXT:
{context}
""".strip()


import json, time, random



def call_llm(review_text, context, temperature=0.2):
    prompt = make_user_prompt(review_text, context)
    # --- Replace this block with your actual API call ---
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role":"system","content":SYSTEM_PROMPT},
                  {"role":"user","content":prompt}],
        temperature=temperature
    )
    content = resp.choices[0].message.content
    return content


def judge(review_text, context, max_retries=3, sleep=2):
    
    for attempt in range(1, max_retries+1):
        raw = call_llm(review_text, context)
        clean_txt = raw.strip('`').split('\n', 1)[-1].rsplit('\n', 1)[0]
        try: 
            try:
                obj = json.loads(clean_txt)
            except json.JSONDecodeError:
                obj = json.loads(raw)
            
            # Minimal validation
            if obj.get("sentiment") not in {"positive","negative","mixed"}:
                print(1)
                raise ValueError("Bad sentiment label")
            if obj.get("justification_score") not in {1,2,3,4,5,6,7,8,9,10}:
                print(obj.get("justification_score"))
                raise ValueError("Bad justification score")
            if not isinstance(obj.get("reasoning",""), str) or not obj["reasoning"]:
                print(3)
                raise ValueError("Missing reasoning")
            return obj
        except Exception as e:
            print(f"Parse/validation error: {e}")
            if attempt == max_retries:
                return 'error while parsing LLM response'
            time.sleep(sleep * attempt)


# Define columns
base_columns = [
    "Title", "Year", "Rating",
    
]

# Add r1–r10 columns dynamically
extra_columns = [f"r{i}" for i in range(1, 11)]

# Create the full DataFrame
data = pd.DataFrame(columns=base_columns + extra_columns)
from selenium.common.exceptions import NoSuchElementException

while True:
    try:
        name=input("Enter your movie name: ")

        driver.get('https://www.imdb.com/?ref_=chtbtm_nv_home')
        time.sleep(2)
        driver.find_element(By.ID, 'suggestion-search').send_keys(name)
        time.sleep(2)
        driver.find_element(By.ID, 'suggestion-search').send_keys(Keys.ARROW_DOWN)
        driver.find_element(By.ID, 'suggestion-search').send_keys(Keys.ENTER)
        time.sleep(2)
        url=driver.current_url
        print('Movie:',driver.find_element(By.TAG_NAME, 'h1').text,driver.find_element(By.CSS_SELECTOR,"div[class='sc-14a487d5-3 ckSjzt'] li:nth-child(1) a:nth-child(1)").text)

        print('IMDb Rating:',driver.find_element(By.XPATH,"//span[@class='ipc-rating-star ipc-rating-star--base ipc-rating-star--imdb rating-star']").text)
        zz=input("Is this the correct movie? (y/n): ")
        if zz.lower()=='y':
            break

    except NoSuchElementException:
        print("Movie not found, please try again.")


data.loc[0,'Title']=driver.find_element(By.TAG_NAME, 'h1').text
data.loc[0,'Year']=driver.find_element(By.CSS_SELECTOR,"div[class='sc-14a487d5-3 ckSjzt'] li:nth-child(1) a:nth-child(1)").text
data.loc[0,'Rating']=driver.find_element(By.XPATH,"//span[@class='ipc-rating-star ipc-rating-star--base ipc-rating-star--imdb rating-star']").text





driver.get(f"https://www.imdb.com/title/{url.split('/')[4]}/reviews/?ref_=tt_ururv_genai_sm")
time.sleep(2)
d=driver.find_element(By.CLASS_NAME,'sc-e1aae3e0-1')
j=0
k=0
while k<10:
    try:
        if 'Spoiler' in d.find_elements(By.TAG_NAME,'article')[j].find_element(By.CLASS_NAME,'ipc-list-card__content').text:
            k-=1
        print('reviews: ------------------------------------------------------------------>\n',d.find_elements(By.TAG_NAME,'article')[j].find_element(By.CLASS_NAME,'ipc-list-card__content').text)
        data.loc[0,f'r{k+1}']=d.find_elements(By.TAG_NAME,'article')[j].find_element(By.CLASS_NAME,'ipc-list-card__content').text
        j+=1
        k+=1
    except IndexError:
        break

for col in range(1, 11):
    data[f'r{col}'] = data[f'r{col}'].str.replace(r'^\d+\s*/10\s*\n*', '', regex=True)
    data[f'r{col}'] = data[f'r{col}'].str.replace(r'\d+\/10', '', regex=True)
    data[f'r{col}'] = data[f'r{col}'].str.strip()

data['production']=None
data['summary']=None
data['critics']=None


print('\n\nSearching Wikipedia for additional movie data.......................................^^^^^^')
for i in range(1):
    try:
        driver.get('https://www.wikipedia.org/')
        time.sleep(5)
        driver.find_element(By.ID,'searchInput').send_keys(data.loc[i,'Title'],' ',str(int(data.loc[i,'Year'])), ' film')
        time.sleep(3)
        driver.find_element(By.ID,'searchInput').send_keys(Keys.ARROW_DOWN)
        driver.find_element(By.ID,'searchInput').send_keys(Keys.ENTER)
        time.sleep(3)
        #driver.find_element(By.CLASS_NAME,'mw-search-results-container').find_elements(By.TAG_NAME,'li')[0].find_element(By.TAG_NAME,'a').click()
        time.sleep(3)
        d=driver.find_element(By.ID,'bodyContent')
        t=d.find_element(By.TAG_NAME,'table')
        movie=[]
        for j in t.find_elements(By.TAG_NAME,'tr'):
            movie.append(j.text)
        movie= '\n'.join(movie) 


        data.loc[i,'production']= movie
        
        summary=[]
        for j in range(5):
            summary.append(d.find_elements(By.TAG_NAME,'p')[j].text)
        sum='\n'.join(summary) 
        data.loc[i,'summary']= movie    
        print('production---------------------------->\n',movie)

        try:
            d.find_element(By.ID, 'Critical_response')
            print('Critical_response found')

            sr = d.find_element(By.CLASS_NAME, 'mw-content-ltr').text
            critics = re.search(r"Critical response(.*?)Accolades", sr, re.DOTALL)

        except:
            # If not found, try Critical_reception
            d.find_element(By.ID, 'Critical_reception')
            print('Critical_reception found')

            sr = d.find_element(By.CLASS_NAME, 'mw-content-ltr').text
            critics = re.search(r"Critical reception(.*?)Accolades", sr, re.DOTALL)

        # Handle the extracted data
        if critics:
            extracted_data = critics.group(1).strip()
        else:
            extracted_data = "Not found"

        data.loc[i, 'critics'] = extracted_data
        print('critics---------------------------->\n',extracted_data)

    except Exception as  e:
        try:
            driver.find_element(By.CLASS_NAME,'mw-search-results-container').find_elements(By.TAG_NAME,'li')[0].find_element(By.TAG_NAME,'a').click()
            time.sleep(3)
            d=driver.find_element(By.ID,'bodyContent')
            t=d.find_element(By.TAG_NAME,'table')
            movie=[]
            for j in t.find_elements(By.TAG_NAME,'tr'):
                movie.append(j.text)
            movie= '\n'.join(movie) 


            data.loc[i,'production']= movie
            summary=[]
            for j in range(5):
                summary.append(d.find_elements(By.TAG_NAME,'p')[j].text)
            sum='\n'.join(summary) 
            data.loc[i,'summary']= movie    


            try:
                # Try to find Critical_response first
                try:
                    d.find_element(By.ID, 'Critical_response')
                    print('Critical_response found')

                    sr = d.find_element(By.CLASS_NAME, 'mw-content-ltr').text
                    critics = re.search(r"Critical response(.*?)Accolades", sr, re.DOTALL)

                except:
                    # If not found, try Critical_reception
                    d.find_element(By.ID, 'Critical_reception')
                    print('Critical_reception found')

                    sr = d.find_element(By.CLASS_NAME, 'mw-content-ltr').text
                    critics = re.search(r"Critical reception(.*?)Accolades", sr, re.DOTALL)

                # Handle the extracted data
                if critics:
                    extracted_data = critics.group(1).strip()
                else:
                    extracted_data = "Not found"

                data.loc[i, 'critics'] = extracted_data

            except Exception as e:
                print(f"Error while extracting critics: {e}")

        except Exception as  e:print(e) 
data.fillna('critical reception sections Not found', inplace=True)
data[f'critics'] = data[f'critics'].str.replace(r'^\[edit\]\s*\n*', '', regex=True)
driver.quit()

 
API_KEY_FILE = os.getenv("OPENAI_API_KEY")
CA_URL = "https://artifactory.arm.com/artifactory/vault.pki/ent-pki/pem/certs/ARM Enterprise PKI Root CA.pem"
CA_PATH = Path.home() / ".config/arm_openai_proxy/ARM-Enterprise-PKI-Root-CA.pem"
BASE_URL = "https://openai-api-proxy.geo.arm.com/api/providers/openai/v1"

if not CA_PATH.exists():
    CA_PATH.parent.mkdir(parents=True, exist_ok=True)
    r = httpx.get(CA_URL, timeout=30.0)
    r.raise_for_status()
    CA_PATH.write_bytes(r.content)
 
ctx = ssl.create_default_context()
ctx.load_verify_locations(cafile=str(CA_PATH))
httpx_client = httpx.Client(verify=ctx)
 
client = OpenAI(
    api_key=API_KEY_FILE,
    base_url=BASE_URL,
    http_client=httpx_client,
)


records = []

for idx, row in data.iterrows():
    title = row.get("Title")
    imdb_rating = row.get("Rating")
    context = build_context(row)
    x=0
    for rcol, rtext in reviews_for_row(row):
        if x==10:
            break
        if 'Spoiler' in rtext:
            continue
        res = judge(rtext, context)
        records.append({
            "Movie": title,
            "IMDb_Rating": imdb_rating,
            "Review": rtext,
            "Sentiment": res["sentiment"],
            "Justification_Score": res["justification_score"],
            "LLM_Reasoning": res["reasoning"],
            
        })
        x+=1


out = pd.DataFrame(records)
for i in records:
    print('\n-------------------------------------------------------------------------------Output-------------------------------------------------------------------------------\n')
    for key, value in i.items():
        print(f"----- {key}: {value} -----\n")
out.to_csv(f'{name} movie_sentiment_validator.csv', index=False)


print('\n-------------------------------------------------------------------------------Summary-------------------------------------------------------------------------------\n\n')

print('Movie : ',out.at[1,'Movie'])
print('IMDb Rating : ',out.at[1,'IMDb_Rating'])
print('Average justification score: ',out['Justification_Score'].mean())
print('Major sentiment: ',out['Sentiment'].mode().iloc[0])