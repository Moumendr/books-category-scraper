import requests
from bs4 import BeautifulSoup
import pandas as pd
from urllib.parse import urljoin
from time import sleep
import random

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

BASE_URL = "https://books.toscrape.com/"


def fetch_soup(url):

    try:
        response = requests.get(url,headers=HEADERS,timeout=10)
        response.raise_for_status()

        sleep(random.uniform(1,2))

        return BeautifulSoup(response.text,"lxml")

    except requests.exceptions.RequestException as e:
        print(f"Network error at {url}: {e}")
        return None


def get_categories():

    soup = fetch_soup(BASE_URL)

    if soup is None:
        return []

    categories = []

    for cat in soup.select("ul.nav-list li")[1:]:

        name = cat.text.strip()
        link = urljoin(BASE_URL,cat.a["href"])

        categories.append({
            "Category":name,
            "Link":link
        })

    return categories


def scrape_products(categories):

    data = []

    rate_map = {"One":1,"Two":2,"Three":3,"Four":4,"Five":5}

    for category in categories:

        link = category["Link"]
        name = category["Category"]

        while link:

            soup = fetch_soup(link)

            if soup is None:
                break

            articles = soup.select("article.product_pod")

            for art in articles:

                title = art.h3.a["title"]
                price = art.find("p",class_="price_color").text
                rate_class = art.find("p",class_="star-rating")["class"][1]
                rate = rate_map.get(rate_class,0)

                availability_tag = art.find("p",class_="instock availability")

                availability = availability_tag.get_text(strip=True) if availability_tag else "Unknown"

                product_link = urljoin(link,art.h3.a["href"])

                data.append({
                    "Title":title,
                    "Price":price,
                    "Rate":rate,
                    "Availability":availability,
                    "Category":name,
                    "Product Link":product_link
                })

            next_btn = soup.find("li",class_="next")

            if next_btn:
                link = urljoin(link,next_btn.a["href"])
            else:
                link = None

    return data


def clean_dataframe(data):

    df = pd.DataFrame(data)

    df = df.drop_duplicates()

    df["Price"] = (
        df["Price"]
        .str.replace("Â£","",regex=False)
        .str.strip()
        .astype(float)
    )

    df = df.fillna({
        "Title":"Unknown",
        "Price":0,
        "Rate":0,
        "Availability":"Unknown",
        "Category":"Unknown",
        "Product Link":"Unknown"
    })

    df = df.sort_values(by="Price",ascending=False).reset_index(drop=True)

    df["Price Category"] = pd.cut(
        df["Price"],
        bins=[-float("inf"),20,30,float("inf")],
        labels=["Cheap","Medium","Expensive"]
    )

    return df


def save_data(df):

    df.to_csv("books_by_category.csv",index=False)
    df.to_excel("books_by_category.xlsx",index=False)


def main():

    categories = get_categories()
    data = scrape_products(categories)
    df = clean_dataframe(data)
    save_data(df)


if __name__ == "__main__":
    main()