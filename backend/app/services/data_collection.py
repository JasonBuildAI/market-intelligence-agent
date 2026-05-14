"""
数据采集服务模块

提供网页抓取、GitHub API 客户端和数据清洗功能
"""

import re
import json
import time
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from urllib.parse import urlparse, urljoin
from dataclasses import dataclass
from enum import Enum

import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential


class DataSourceType(str, Enum):
    """数据源类型"""
    OFFICIAL_WEBSITE = "official_website"
    GITHUB = "github"
    TECH_BLOG = "tech_blog"
    SOCIAL_MEDIA = "social_media"


@dataclass
class ScrapedContent:
    """抓取内容数据结构"""
    url: str
    title: str
    content: str
    content_type: str
    author: Optional[str] = None
    published_date: Optional[str] = None
    tags: List[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.metadata is None:
            self.metadata = {}


@dataclass
class GitHubRepoInfo:
    """GitHub 仓库信息"""
    name: str
    full_name: str
    description: Optional[str]
    url: str
    stars: int
    forks: int
    language: Optional[str]
    topics: List[str]
    created_at: str
    updated_at: str
    homepage: Optional[str]
    license: Optional[str]
    open_issues: int
    subscribers_count: int
    clone_url: str
    default_branch: str


class WebScraper:
    """网页抓取工具类"""
    
    DEFAULT_HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }
    
    TIMEOUT = 30
    MAX_RETRIES = 3
    
    def __init__(self, headers: Optional[Dict[str, str]] = None, timeout: int = TIMEOUT):
        self.headers = headers or self.DEFAULT_HEADERS.copy()
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def fetch(self, url: str, method: str = "GET", **kwargs) -> requests.Response:
        """带重试的 HTTP 请求"""
        response = self.session.request(method, url, timeout=self.timeout, **kwargs)
        response.raise_for_status()
        return response
    
    def scrape_page(self, url: str, extract_type: str = "content") -> ScrapedContent:
        """抓取网页内容
        
        Args:
            url: 网页 URL
            extract_type: 提取类型 ("content", "metadata", "links", "full")
            
        Returns:
            ScrapedContent 对象
        """
        response = self.fetch(url)
        soup = BeautifulSoup(response.text, "html.parser")
        
        title = self._extract_title(soup)
        content = self._extract_content(soup, extract_type)
        metadata = self._extract_metadata(soup)
        author = self._extract_author(soup)
        published_date = self._extract_published_date(soup)
        tags = self._extract_tags(soup)
        
        return ScrapedContent(
            url=url,
            title=title,
            content=content,
            content_type=extract_type,
            author=author,
            published_date=published_date,
            tags=tags,
            metadata=metadata
        )
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """提取页面标题"""
        title_tag = soup.find("title")
        if title_tag:
            return title_tag.get_text(strip=True)
        
        h1_tag = soup.find("h1")
        if h1_tag:
            return h1_tag.get_text(strip=True)
        
        og_title = soup.find("meta", property="og:title")
        if og_title:
            return og_title.get("content", "")
        
        return ""
    
    def _extract_content(self, soup: BeautifulSoup, extract_type: str) -> str:
        """提取页面内容"""
        if extract_type == "metadata":
            return ""
        
        for script in soup(["script", "style", "nav", "header", "footer", "aside"]):
            script.decompose()
        
        main_content = soup.find("main") or soup.find("article") or soup.find("div", class_=re.compile(r"content|article|post|main"))
        
        if main_content:
            content = main_content.get_text(separator="\n", strip=True)
        else:
            body = soup.find("body")
            content = body.get_text(separator="\n", strip=True) if body else ""
        
        content = self._clean_text(content)
        return content
    
    def _extract_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """提取页面元数据"""
        metadata = {}
        
        meta_tags = {
            "description": ["meta[name=description]", "meta[property=og:description]"],
            "keywords": "meta[name=keywords]",
            "author": "meta[name=author]",
            "og_title": "meta[property=og:title]",
            "og_description": "meta[property=og:description]",
            "og_image": "meta[property=og:image]",
            "twitter_card": "meta[name=twitter:card]",
            "twitter_title": "meta[name=twitter:title]",
            "twitter_description": "meta[name=twitter:description]",
        }
        
        for key, selectors in metadata_tags.items():
            if isinstance(selectors, str):
                selectors = [selectors]
            
            for selector in selectors:
                tag = soup.select_one(selector)
                if tag:
                    content = tag.get("content", "")
                    if content:
                        metadata[key] = content
                        break
        
        return metadata
    
    def _extract_author(self, soup: BeautifulSoup) -> Optional[str]:
        """提取作者信息"""
        author_tag = soup.find("meta", {"name": "author"}) or soup.find("meta", {"property": "article:author"})
        if author_tag:
            return author_tag.get("content")
        
        author_elem = soup.find(class_=re.compile(r"author|byline"))
        if author_elem:
            return author_elem.get_text(strip=True)
        
        return None
    
    def _extract_published_date(self, soup: BeautifulSoup) -> Optional[str]:
        """提取发布日期"""
        date_selectors = [
            "meta[property=article:published_time]",
            "meta[name=publication_date]",
            "time[datetime]",
            {"name": "date"},
        ]
        
        for selector in date_selectors:
            if isinstance(selector, dict):
                tag = soup.find(**selector)
            else:
                tag = soup.select_one(selector)
            
            if tag:
                if tag.name == "time" and tag.get("datetime"):
                    return tag["datetime"]
                content = tag.get("content") or tag.get_text(strip=True)
                if content:
                    return content
        
        return None
    
    def _extract_tags(self, soup: BeautifulSoup) -> List[str]:
        """提取标签"""
        tags = []
        
        tag_elements = soup.find_all("a", class_=re.compile(r"tag|label"))
        tags.extend([tag.get_text(strip=True) for tag in tag_elements])
        
        meta_keywords = soup.find("meta", {"name": "keywords"})
        if meta_keywords and meta_keywords.get("content"):
            tags.extend([t.strip() for t in meta_keywords["content"].split(",")])
        
        return list(set(tags))[:20]
    
    def _clean_text(self, text: str) -> str:
        """清洗文本"""
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r" {2,}", " ", text)
        text = text.strip()
        return text
    
    def extract_links(self, url: str, base_url: Optional[str] = None) -> List[str]:
        """提取页面所有链接
        
        Args:
            url: 页面 URL
            base_url: 用于解析相对路径的基准 URL
            
        Returns:
            链接列表
        """
        response = self.fetch(url)
        soup = BeautifulSoup(response.text, "html.parser")
        
        links = []
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            
            if href.startswith("//"):
                href = "https:" + href
            elif href.startswith("/"):
                if base_url:
                    href = urljoin(base_url, href)
                else:
                    parsed = urlparse(url)
                    href = f"{parsed.scheme}://{parsed.netloc}{href}"
            elif not href.startswith(("http://", "https://")):
                continue
            
            if href.startswith("http"):
                links.append(href)
        
        return list(set(links))
    
    def close(self):
        """关闭会话"""
        self.session.close()


class GitHubClient:
    """GitHub API 客户端"""
    
    BASE_URL = "https://api.github.com"
    
    def __init__(self, token: Optional[str] = None):
        self.token = token
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "CompetitorAnalysisAgent/1.0"
        })
        
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"
    
    def get_rate_limit(self) -> Dict[str, Any]:
        """获取 API 速率限制"""
        response = self.session.get(f"{self.BASE_URL}/rate_limit")
        response.raise_for_status()
        return response.json()
    
    def get_repo(self, owner: str, repo: str) -> GitHubRepoInfo:
        """获取仓库信息
        
        Args:
            owner: 仓库所有者
            repo: 仓库名称
            
        Returns:
            GitHubRepoInfo 对象
        """
        response = self.session.get(f"{self.BASE_URL}/repos/{owner}/{repo}")
        response.raise_for_status()
        data = response.json()
        
        return GitHubRepoInfo(
            name=data["name"],
            full_name=data["full_name"],
            description=data.get("description"),
            url=data["html_url"],
            stars=data["stargazers_count"],
            forks=data["forks_count"],
            language=data.get("language"),
            topics=data.get("topics", []),
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            homepage=data.get("homepage"),
            license=data.get("license", {}).get("name") if data.get("license") else None,
            open_issues=data["open_issues_count"],
            subscribers_count=data["subscribers_count"],
            clone_url=data["clone_url"],
            default_branch=data["default_branch"]
        )
    
    def get_repo_readme(self, owner: str, repo: str) -> Optional[str]:
        """获取仓库 README 内容"""
        response = self.session.get(f"{self.BASE_URL}/repos/{owner}/{repo}/readme")
        if response.status_code == 200:
            import base64
            content = response.json()
            if content.get("encoding") == "base64":
                return base64.b64decode(content["content"]).decode("utf-8")
        return None
    
    def get_repo_contents(self, owner: str, repo: str, path: str = "") -> List[Dict[str, Any]]:
        """获取仓库目录内容"""
        url = f"{self.BASE_URL}/repos/{owner}/{repo}/contents/{path}"
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()
    
    def get_repo_commits(
        self,
        owner: str,
        repo: str,
        since: Optional[str] = None,
        until: Optional[str] = None,
        per_page: int = 30
    ) -> List[Dict[str, Any]]:
        """获取仓库提交记录"""
        params = {"per_page": per_page}
        if since:
            params["since"] = since
        if until:
            params["until"] = until
        
        response = self.session.get(
            f"{self.BASE_URL}/repos/{owner}/{repo}/commits",
            params=params
        )
        response.raise_for_status()
        return response.json()
    
    def get_repo_releases(
        self,
        owner: str,
        repo: str,
        per_page: int = 30
    ) -> List[Dict[str, Any]]:
        """获取仓库发布版本"""
        response = self.session.get(
            f"{self.BASE_URL}/repos/{owner}/{repo}/releases",
            params={"per_page": per_page}
        )
        response.raise_for_status()
        return response.json()
    
    def search_repos(
        self,
        query: str,
        sort: Optional[str] = None,
        order: str = "desc",
        per_page: int = 30
    ) -> Dict[str, Any]:
        """搜索仓库"""
        params = {
            "q": query,
            "order": order,
            "per_page": per_page
        }
        if sort:
            params["sort"] = sort
        
        response = self.session.get(f"{self.BASE_URL}/search/repositories", params=params)
        response.raise_for_status()
        return response.json()
    
    def get_repo_languages(self, owner: str, repo: str) -> Dict[str, int]:
        """获取仓库编程语言分布"""
        response = self.session.get(f"{self.BASE_URL}/repos/{owner}/{repo}/languages")
        response.raise_for_status()
        return response.json()
    
    def get_repo_topics(self, owner: str, repo: str) -> List[str]:
        """获取仓库主题标签"""
        response = self.session.get(f"{self.BASE_URL}/repos/{owner}/{repo}/topics")
        response.raise_for_status()
        data = response.json()
        return data.get("names", [])
    
    def close(self):
        """关闭会话"""
        self.session.close()


class DataCleaner:
    """数据清洗工具"""
    
    @staticmethod
    def clean_html(raw_html: str) -> str:
        """清洗 HTML 标签"""
        soup = BeautifulSoup(raw_html, "html.parser")
        text = soup.get_text(separator=" ", strip=True)
        return text
    
    @staticmethod
    def remove_extra_whitespace(text: str) -> str:
        """移除多余空白字符"""
        text = re.sub(r"\s+", " ", text)
        return text.strip()
    
    @staticmethod
    def remove_urls(text: str) -> str:
        """移除 URL"""
        url_pattern = r"https?://\S+"
        return re.sub(url_pattern, "", text)
    
    @staticmethod
    def extract_emails(text: str) -> List[str]:
        """提取邮箱地址"""
        email_pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
        return re.findall(email_pattern, text)
    
    @staticmethod
    def extract_numbers(text: str) -> List[str]:
        """提取数字"""
        number_pattern = r"\d+(?:\.\d+)?"
        return re.findall(number_pattern, text)
    
    @staticmethod
    def normalize_price(text: str) -> Optional[float]:
        """标准化价格"""
        price_pattern = r"[\$¥€£]?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)"
        match = re.search(price_pattern, text)
        if match:
            price_str = match.group(1).replace(",", "")
            return float(price_str)
        return None
    
    @staticmethod
    def extract_features(text: str) -> List[str]:
        """提取功能列表"""
        feature_patterns = [
            r"[-•*]\s*(.+?)(?=\n|$)",
            r"\d+\.\s*(.+?)(?=\n|$)",
        ]
        
        features = []
        for pattern in feature_patterns:
            matches = re.findall(pattern, text, re.MULTILINE)
            features.extend(matches)
        
        features = [f.strip() for f in features if len(f.strip()) > 3]
        return list(set(features))
    
    @staticmethod
    def clean_json_string(text: str) -> str:
        """清洗 JSON 字符串"""
        text = text.replace("'", "'").replace("'", "'")
        text = text.replace(""", '"').replace(""", '"')
        text = text.replace("–", "-").replace("—", "-")
        text = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", text)
        return text
    
    @staticmethod
    def truncate_text(text: str, max_length: int = 10000, suffix: str = "...") -> str:
        """截断文本"""
        if len(text) <= max_length:
            return text
        return text[:max_length - len(suffix)] + suffix
    
    @staticmethod
    def deduplicate_list(items: List[Any]) -> List[Any]:
        """去重列表"""
        seen = set()
        result = []
        for item in items:
            item_key = str(item)
            if item_key not in seen:
                seen.add(item_key)
                result.append(item)
        return result
    
    @staticmethod
    def filter_by_length(items: List[str], min_length: int = 10, max_length: int = 5000) -> List[str]:
        """按长度过滤"""
        return [item for item in items if min_length <= len(item) <= max_length]
    
    @staticmethod
    def normalize_whitespace(text: str) -> str:
        """标准化空白"""
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
    
    @staticmethod
    def extract_json_from_text(text: str) -> Optional[Dict]:
        """从文本中提取 JSON"""
        json_pattern = r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}"
        matches = re.findall(json_pattern, text, re.DOTALL)
        
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue
        
        return None


class DataAggregator:
    """数据聚合工具"""
    
    @staticmethod
    def merge_competitor_data(data_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """合并竞品数据"""
        merged = {
            "basic_info": {},
            "products": [],
            "pricing": [],
            "features": [],
            "technologies": [],
            "contacts": []
        }
        
        for data in data_list:
            data_type = data.get("type", "unknown")
            
            if data_type == "basic":
                merged["basic_info"].update(data.get("content", {}))
            elif data_type == "product":
                merged["products"].append(data.get("content", {}))
            elif data_type == "pricing":
                merged["pricing"].append(data.get("content", {}))
            elif data_type == "feature":
                merged["features"].extend(data.get("content", []))
            elif data_type == "technology":
                merged["technologies"].extend(data.get("content", []))
            elif data_type == "contact":
                merged["contacts"].append(data.get("content", {}))
        
        merged["features"] = DataCleaner.deduplicate_list(merged["features"])
        merged["technologies"] = DataCleaner.deduplicate_list(merged["technologies"])
        
        return merged
    
    @staticmethod
    def calculate_source_credibility(source_type: str, domain: str) -> float:
        """计算数据源可信度"""
        credibility_scores = {
            "official_website": 0.9,
            "github": 0.85,
            "tech_blog": 0.7,
            "social_media": 0.5,
            "forum": 0.4,
            "news": 0.6,
            "third_party": 0.5
        }
        
        base_score = credibility_scores.get(source_type, 0.5)
        
        if source_type == "official_website":
            if any(tld in domain for tld in [".com", ".io", ".co"]):
                base_score += 0.05
        
        return min(base_score, 1.0)
    
    @staticmethod
    def aggregate_text_by_dimension(texts: List[str]) -> Dict[str, List[str]]:
        """按维度聚合文本"""
        dimensions = {
            "product": [],
            "pricing": [],
            "features": [],
            "technology": [],
            "marketing": [],
            "general": []
        }
        
        keywords = {
            "product": ["product", "feature", "function", "capability", "solution", "tool"],
            "pricing": ["price", "cost", "plan", "tier", "subscription", "fee", "pricing"],
            "technology": ["technology", "tech", "stack", "framework", "database", "architecture"],
            "marketing": ["marketing", "brand", "positioning", "audience", "market"]
        }
        
        for text in texts:
            text_lower = text.lower()
            categorized = False
            
            for dim, dim_keywords in keywords.items():
                if any(kw in text_lower for kw in dim_keywords):
                    dimensions[dim].append(text)
                    categorized = True
                    break
            
            if not categorized:
                dimensions["general"].append(text)
        
        return dimensions


def get_data_collection_service(
    github_token: Optional[str] = None
) -> Tuple[WebScraper, GitHubClient, DataCleaner]:
    """获取数据采集服务实例"""
    scraper = WebScraper()
    github = GitHubClient(token=github_token)
    cleaner = DataCleaner()
    
    return scraper, github, cleaner
