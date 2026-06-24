import re
import random
import requests
from bs4 import BeautifulSoup
from urllib.parse import unquote

#We use 6 different browser agents that are given randomly in each run to minimize the chances of being blocked out
def random_agent():
    agents = [
        #Chrome
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36',

        #Firefox
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:152.0) Gecko/20100101 Firefox/152.0',

        #Vivaldi
        'Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36 Vivaldi/8.0.4033.46',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36 Vivaldi/8.0.4033.46'
    ]
    return {'User-Agent':random.choice(agents)}


def clean_wiki(extracts):
    if not extracts:
        return "-"
    
    #Basic html wikipedia format cleaning to analyse the data later
    text = re.sub(r'\[.*?\]', '', extracts)
    text = re.sub(r'<br\s*/?>|<hr\s*/?>', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip() if text.strip() else "-"

def extract(url):
    print(f"\nDownloading data from: {url}...")
    try:
        headers = random_agent()
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
    except Exception as e:
        print(f"Error during download: {e}")
        return

    content = response.text
    soup = BeautifulSoup(content, 'html.parser')
    
    #Finds Climate table
    infobox = soup.find('table', class_=re.compile(r'infobox'))
    infobox = str(infobox) if infobox else ""
    
    climate_table = None
    for table in soup.find_all('table'):

        if 'Climate data for' in table.get_text() or 'Average high' in table.get_text():
            climate_table = str(table)
            break
    climate = climate_table if climate_table else ""

    results = {}

    #CITY NAME 
    name = "-"
    
    # We first search for the class "fn org" for the general english name 
    fn_org = re.search(r'class="[^"]*fn\s+org[^"]*"[^>]*>(.*?)</div>', infobox, re.DOTALL)
    if fn_org:
        name = clean_wiki(fn_org.group(1))
    else:
        #I we dont find it, we search for the class "nickname ib-settlement-native" which contains the native name
        name = re.search(r'class="[^"]*nickname\s+ib-settlement-native[^"]*"[^>]*>(.*?)</div>', infobox, re.DOTALL)
        if name:
            name = clean_wiki(name.group(1))
        else:
            #If nothing works we just take the end of the url which is almost always the name
            url = url.strip().rstrip('/').split('/')[-1]
            name = unquote(url).replace('_', ' ')
           
    print(" Scraping Results ")
    print("-"*40)
    print('City Name:',name)

    # POPULATION - infobox match, we search for the word Population and then try to find the
    # urban population by matching exactly the word Urban to prevent missmatches with lowercase versions
    # if we can't find it we just get the first value after matching the word population

    urban = re.search(r'>\s*Population\s*<(?:(?!class="infobox-header").)*?>[^<]*Urban[^<]*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.DOTALL)
    if urban:
        print("Pupulation:",clean_wiki(urban.group(1)))
    else:
        population = re.search(r'>\s*Population\s*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox,re.DOTALL)
        print( "Population:", clean_wiki(population.group(1)) if population else "-")

    # AREA - infobox match, same logic as the population but with the area

    area = re.search(r'>\s*Area\s*<(?:(?!class="infobox-header").)*?>[^<]*Urban[^<]*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.DOTALL)
    if area:
        print("Area:",clean_wiki(area.group(1)))
    else:
        area = re.search(r'>\s*Area\s*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.DOTALL)
        print( "area:", clean_wiki(area.group(1)) if area else "-")

    #COUNTRY REGION - infobox match
    country = re.search(r'>\s*Country\s*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.DOTALL)
    region = re.search(r'>[^<]*region[^<]*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.IGNORECASE | re.DOTALL)
    print("Country:", clean_wiki(country.group(1)) if country else "-")
    print("Region:", clean_wiki(region.group(1)) if region else "-")

    #COORDINATES - uses classes "latitude" and "longitude" found inside the infobox
    latitude = re.search(r'<span class="latitude"[^>]*>(.*?)</span>', infobox)
    longitude = re.search(r'<span class="longitude"[^>]*>(.*?)</span>', infobox)
    latitude = clean_wiki(latitude.group(1)) if latitude else ""
    longitude = clean_wiki(longitude.group(1)) if longitude else ""
    print("Geographical Coordinates:",f"{latitude}, {longitude}" if latitude and longitude else "-")

    #ELEVATION - infobox match
    elevation = re.search(r'>\s*Elevation\s*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.IGNORECASE | re.DOTALL)
    if elevation:
        print("Elevation:", clean_wiki(elevation.group(1)) )
    else:
        # If we cant find Elevation, we search for Highest and Lowest values which are usually provided
        highelev = re.search(r'>\s*Highest\s+elevation\s*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.IGNORECASE | re.DOTALL)
        lowelev = re.search(r'>\s*Lowest\s+elevation\s*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.IGNORECASE | re.DOTALL)
        
        highelev = clean_wiki(highelev.group(1)) if highelev else "-"
        lowelev = clean_wiki(lowelev.group(1)) if lowelev else "-"
        
        if highelev != "-" and lowelev != "-":
            print("Elevation:", f"Highest: {highelev} / Lowest: {lowelev}" )
        elif highelev != "-":
            print("Elevation:", f"Highest: {highelev}")
        elif lowelev != "-":
            print("Elevation:", f"Lowest: {lowelev}")
        else:
            print("Elevation: -")
 
    #TIME ZONE - infobox match
    timezone = re.search(r'>\s*Time\s*zone\s*<.*?<td[^>]*class="infobox-data"[^>]*>(.*?)</td>', infobox, re.IGNORECASE | re.DOTALL)
    print("Time Zone:",clean_wiki(timezone.group(1)) if timezone else "-")

    # TEMPERATURE - Searches for the word daily mean/Mean daily maximum/minimum inside the climate table (if the table exists)
    # when it finds the coresponding row it gets the last cells value (which is year)

    max_temp = "-"
    if climate:
        maximum = re.search(r'<tr[^>]*>.*?(Mean daily maximum|Average high).*?</tr>', climate, re.IGNORECASE | re.DOTALL)
        if maximum:
            cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', maximum.group(0), re.IGNORECASE | re.DOTALL)
            if cells:
                max_temp = clean_wiki(cells[-1])
    print("Maximum yearly temperature °C (°F):", max_temp)

    avg_temp = "-"
    if climate:
        avarage = re.search(r'<tr[^>]*>.*?(Daily mean).*?</tr>', climate, re.IGNORECASE | re.DOTALL)
        if avarage:
            cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', avarage.group(0), re.IGNORECASE | re.DOTALL)
            if cells:
                avg_temp = clean_wiki(cells[-1]) 
    print("Average yearly temperature °C (°F):", avg_temp)

    min_temp = "-"
    if climate:
        minimum = re.search(r'<tr[^>]*>.*?(Mean daily minimum|Average low).*?</tr>', climate, re.IGNORECASE | re.DOTALL)
        if minimum:
            cells = re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', minimum.group(0), re.IGNORECASE | re.DOTALL)
            if cells:
                min_temp = clean_wiki(cells[-1])
    print("Lowest yearly temperature °C (°F):", min_temp)



if __name__ == "__main__":
    print("Wikipedia City Data Scraper via URL")
    while True:
        url = input("Insert URL (or press Enter to exit): ").strip()
        if not url:
            break

        url = re.sub(r'//[a-z\-]+\.wikipedia\.org', '//en.wikipedia.org', url)
        extract(url)