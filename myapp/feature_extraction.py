import ipaddress
import re
import urllib.request
from bs4 import BeautifulSoup
import socket
import requests
from googlesearch import search
import whois
from datetime import datetime, date
import time
from dateutil.parser import parse as date_parse


def diff_month(d1, d2):
    return (d1.year - d2.year) * 12 + d1.month - d2.month


def generate_data_set(url):
    print(url, 'Processing URL')
    data_set = []

    # URL Standardization
    if not re.match(r"^https?", url):
        url = "http://" + url

    try:
        response = requests.get(url, timeout=5)
        soup = BeautifulSoup(response.text, 'html.parser')
    except:
        response = ""
        soup = -999

    # Extract Domain
    try:
        domain = re.findall(r"://([^/]+)/?", url)[0]
        if domain.startswith("www."):
            domain = domain.replace("www.", "")
    except:
        domain = url

    # WHOIS Data
    whois_response = None
    registration_length = 0
    try:
        whois_response = whois.whois(domain)
    except:
        whois_response = None

    # Page rank checker (checkpagerank.net)
    try:
        rank_checker_response = requests.post(
            "https://www.checkpagerank.net/index.php",
            {"name": domain},
            timeout=5
        )
        global_rank = int(re.findall(r"Global Rank: ([0-9]+)", rank_checker_response.text)[0])
    except:
        global_rank = -1

    # 1. IP Address
    try:
        ipaddress.ip_address(domain)
        data_set.append(-1)
    except:
        data_set.append(1)

    # 2. URL Length
    if len(url) < 54:
        data_set.append(1)
    elif len(url) <= 75:
        data_set.append(0)
    else:
        data_set.append(-1)

    # 3. Shortening Services
    match = re.search(
        'bit\.ly|goo\.gl|shorte\.st|go2l\.ink|x\.co|ow\.ly|t\.co|tinyurl|tr\.im|is\.gd|cli\.gs|'
        'yfrog\.com|migre\.me|ff\.im|tiny\.cc|url4\.eu|twit\.ac|su\.pr|twurl\.nl|snipurl\.com|'
        'short\.to|budurl\.com|ping\.fm|post\.ly|just\.as|bkite\.com|snipr\.com|fic\.kr|loopt\.us|'
        'doiop\.com|short\.ie|kl\.am|wp\.me|rubyurl\.com|om\.ly|to\.ly|bit\.do|lnkd\.in|'
        'db\.tt|qr\.ae|adf\.ly|bitly\.com|cur\.lv|ity\.im|q\.gs|po\.st|bc\.vc|u\.to|j\.mp|'
        'buzurl\.com|cutt\.us|u\.bb|yourls\.org|x\.co|scrnch\.me|vzturl\.com|qr\.net|v\.gd',
        url
    )
    data_set.append(-1 if match else 1)

    # 4. @ Symbol
    data_set.append(-1 if "@" in url else 1)

    # 5. Double Slash Redirecting
    lst = [x.start() for x in re.finditer('//', url)]
    data_set.append(-1 if lst[-1] > 6 else 1)

    # 6. Prefix-Suffix
    data_set.append(-1 if re.findall(r"https?://[^\-]+-[^\-]+/", url) else 1)

    # 7. Subdomain
    dot_count = len(re.findall("\.", url))
    if dot_count == 1:
        data_set.append(1)
    elif dot_count == 2:
        data_set.append(0)
    else:
        data_set.append(-1)

    # 8. SSL Final State
    try:
        if response and response.text:
            data_set.append(1)
        else:
            data_set.append(-1)
    except:
        data_set.append(-1)

    # 9. Domain Registration Length
    try:
        if whois_response and whois_response.expiration_date:
            expiration_date = whois_response.expiration_date
            if isinstance(expiration_date, list):
                expiration_date = min(expiration_date)
            today = datetime.today()
            registration_length = abs((expiration_date - today).days)

            if registration_length / 365 <= 1:
                data_set.append(-1)
            else:
                data_set.append(1)
        else:
            data_set.append(-1)
    except:
        data_set.append(-1)

    # 10. Favicon - FIXED: Always append a value
    favicon_found = False
    if soup != -999:
        try:
            for head in soup.find_all('head'):
                for link in soup.find_all('link', href=True):
                    dots = [x.start() for x in re.finditer('\.', link['href'])]
                    if url in link['href'] or domain in link['href'] or len(dots) == 1:
                        data_set.append(1)
                        favicon_found = True
                        break
                    else:
                        data_set.append(-1)
                        favicon_found = True
                        break
                if favicon_found:
                    break
        except:
            pass

    if not favicon_found:
        data_set.append(-1)

    # 11. Port
    try:
        port = domain.split(":")[1]
        data_set.append(-1 if port else 1)
    except:
        data_set.append(1)

    # 12. HTTPS Token
    data_set.append(1 if url.startswith("https://") else -1)

    # 13. Request URL
    i = 0
    success = 0
    if soup != -999:
        for tag in soup.find_all(['img', 'audio', 'embed', 'iframe'], src=True):
            dots = [x.start() for x in re.finditer('\.', tag['src'])]
            if url in tag['src'] or domain in tag['src'] or len(dots) == 1:
                success += 1
            i += 1

        try:
            percentage = success / float(i) * 100
            if percentage < 22.0:
                data_set.append(1)
            elif percentage < 61.0:
                data_set.append(0)
            else:
                data_set.append(-1)
        except:
            data_set.append(1)
    else:
        data_set.append(-1)

    # 14. URL of Anchor
    if soup == -999:
        data_set.append(-1)
    else:
        unsafe = 0
        i = 0
        for a in soup.find_all('a', href=True):
            if "#" in a['href'] or "javascript" in a['href'].lower() or "mailto" in a['href'].lower() or not (
                    url in a['href'] or domain in a['href']):
                unsafe += 1
            i += 1

        try:
            percentage = unsafe / float(i) * 100
        except:
            percentage = 0

        if percentage < 31:
            data_set.append(1)
        elif percentage < 67:
            data_set.append(0)
        else:
            data_set.append(-1)

    # 15. Links in Tags
    if soup == -999:
        data_set.append(-1)
    else:
        i = 0
        success = 0
        for link in soup.find_all('link', href=True):
            dots = [x.start() for x in re.finditer('\.', link['href'])]
            if url in link['href'] or domain in link['href'] or len(dots) == 1:
                success += 1
            i += 1

        for script in soup.find_all('script', src=True):
            dots = [x.start() for x in re.finditer('\.', script['src'])]
            if url in script['src'] or domain in script['src'] or len(dots) == 1:
                success += 1
            i += 1

        try:
            percentage = success / float(i) * 100
        except:
            percentage = 0

        if percentage < 17:
            data_set.append(1)
        elif percentage < 81:
            data_set.append(0)
        else:
            data_set.append(-1)

    # 16. SFH - FIXED: Always append a value
    form_found = False
    if soup != -999:
        for form in soup.find_all('form', action=True):
            action = form['action']
            if action == "" or action == "about:blank":
                data_set.append(-1)
            elif url not in action and domain not in action:
                data_set.append(0)
            else:
                data_set.append(1)
            form_found = True
            break

    if not form_found:
        data_set.append(1)  # No form is generally safe

    # 17. Submitting to Email
    if response == "":
        data_set.append(-1)
    else:
        data_set.append(1 if re.findall(r"[mail\(\)|mailto:?]", response.text) else -1)

    # 18. Abnormal URL
    if response == "":
        data_set.append(-1)
    else:
        data_set.append(1 if response.text == "" else -1)

    # 19. Redirect
    if response == "":
        data_set.append(-1)
    else:
        if len(response.history) <= 1:
            data_set.append(-1)
        elif len(response.history) <= 4:
            data_set.append(0)
        else:
            data_set.append(1)

    # 20. On Mouseover
    if response == "":
        data_set.append(-1)
    else:
        data_set.append(1 if re.findall("<script>.+onmouseover.+</script>", response.text) else -1)

    # 21. Right Click
    if response == "":
        data_set.append(-1)
    else:
        data_set.append(1 if re.findall(r"event.button ?== ?2", response.text) else -1)

    # 22. Popup Window
    if response == "":
        data_set.append(-1)
    else:
        data_set.append(1 if "alert(" in response.text else -1)

    # 23. Iframe
    if response == "":
        data_set.append(-1)
    else:
        data_set.append(1 if re.findall(r"[<iframe>|<frameBorder>]", response.text) else -1)

    # 24. Age of Domain - FIXED: Corrected logic
    try:
        if whois_response and whois_response.creation_date:
            reg_date = whois_response.creation_date
            if isinstance(reg_date, list):
                reg_date = reg_date[0]
            age = diff_month(date.today(), reg_date.date())
            # FIXED: Domain LESS than 6 months is suspicious (-1)
            data_set.append(-1 if age < 6 else 1)
        else:
            data_set.append(-1)
    except:
        data_set.append(-1)

    # 25. DNS Record
    try:
        if whois_response:
            if registration_length / 365 <= 1:
                data_set.append(-1)
            else:
                data_set.append(1)
        else:
            data_set.append(-1)
    except:
        data_set.append(-1)

    # 26. Web Traffic (Alexa — deprecated but kept for compatibility)
    try:
        alexa = BeautifulSoup(
            urllib.request.urlopen("http://data.alexa.com/data?cli=10&dat=s&url=" + url).read(),
            "xml"
        )
        rank = int(alexa.find("REACH")['RANK'])
        data_set.append(1 if rank < 100000 else 0)
    except:
        data_set.append(-1)

    # 27. Page Rank
    try:
        if global_rank > 0 and global_rank < 100000:
            data_set.append(-1)
        else:
            data_set.append(1)
    except:
        data_set.append(1)

    # 28. Google Index
    try:
        site = list(search(url, num_results=5))
        data_set.append(1 if site else -1)
    except:
        data_set.append(-1)

    # 29. Links pointing to page
    if response == "":
        data_set.append(-1)
    else:
        num_links = len(re.findall(r"<a href=", response.text))
        if num_links == 0:
            data_set.append(1)
        elif num_links <= 2:
            data_set.append(0)
        else:
            data_set.append(-1)

    # 30. Statistical Report
    url_match = re.search(
        'at\.ua|usa\.cc|baltazarpresentes\.com\.br|pe\.hu|esy\.es|hol\.es|myjino\.ru|96\.lt|ow\.ly',
        url
    )
    try:
        ip_address = socket.gethostbyname(domain)
        ip_match = re.search(
            '146\.112\.61\.108|213\.174\.157\.151|121\.50\.168\.88|192\.185\.217\.116|78\.46\.211\.158|'
            '181\.174\.165\.13',
            ip_address
        )
        if url_match or ip_match:
            data_set.append(-1)
        else:
            data_set.append(1)
    except:
        data_set.append(-1)

    print(f"Generated {len(data_set)} features")
    return data_set