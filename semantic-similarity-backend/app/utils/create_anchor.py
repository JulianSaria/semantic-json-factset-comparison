from urllib.parse import urlparse
import re


def create_anchor(source):
    netloc = urlparse(source).netloc
    domain = re.sub(r'^(www\.)|(\.[a-z]{2,})$', '', netloc)
    return f'<a href="{source}">{domain}</a>'
