"""Tool wrappers for ShizoAI agents — runtime port.

Originally: build/shared/my_tools.py
Stripped:
  - ``import streamlit as st`` (used in ``is_valid`` for ``st.warning``)
  - ``t('warning.parameter_mandatory', ...)`` call inside ``is_valid``

The CrewAI tool imports (``crewai_tools.*``) and the custom-tool
imports (``tools.*``) are kept verbatim — they are part of the real
runtime surface. If a custom tool is missing, the import will fail
loudly, which is the desired behaviour.

Behaviour change: ``is_valid()`` no longer prints a Streamlit warning.
Callers should render their own UI feedback when validation fails.
"""
import os
from app.runtime.utils import rnd_id
from app.runtime.i18n import t
from crewai_tools import (
    CodeInterpreterTool,
    ScrapeElementFromWebsiteTool,
    TXTSearchTool,
    SeleniumScrapingTool,
    PDFSearchTool,
    MDXSearchTool,
    JSONSearchTool,
    GithubSearchTool,
    EXASearchTool,
    DOCXSearchTool,
    CSVSearchTool,
    ScrapeWebsiteTool,
    FileReadTool,
    DirectorySearchTool,
    DirectoryReadTool,
    CodeDocsSearchTool,
    YoutubeVideoSearchTool,
    SerperDevTool,
    YoutubeChannelSearchTool,
    WebsiteSearchTool,
)
from tools.CSVSearchToolEnhanced import CSVSearchToolEnhanced
from tools.CustomApiTool import CustomApiTool
from tools.CustomCodeInterpreterTool import CustomCodeInterpreterTool
from tools.CustomFileWriteTool import CustomFileWriteTool
from tools.ScrapeWebsiteToolEnhanced import ScrapeWebsiteToolEnhanced
from tools.ScrapflyScrapeWebsiteTool import ScrapflyScrapeWebsiteTool
from tools.DuckDuckGoSearchTool import DuckDuckGoSearchTool
from langchain_community.tools import YahooFinanceNewsTool


class MyTool:
    def __init__(self, tool_id, name, description, parameters, **kwargs):
        self.tool_id = tool_id or rnd_id()
        self.name = name
        self.description = description
        self.parameters = kwargs
        self.parameters_metadata = parameters

    def create_tool(self):
        pass

    def get_parameters(self):
        return self.parameters

    def set_parameters(self, **kwargs):
        self.parameters.update(kwargs)

    def get_parameter_names(self):
        return list(self.parameters_metadata.keys())

    def is_parameter_mandatory(self, param_name):
        return self.parameters_metadata.get(param_name, {}).get('mandatory', False)

    def is_valid(self, show_warning: bool = False):
        for param_name, metadata in self.parameters_metadata.items():
            if metadata['mandatory'] and not self.parameters.get(param_name):
                if show_warning:
                    # Streamlit ``st.warning`` removed; raise so the UI layer
                    # is forced to handle this case explicitly.
                    raise ValueError(
                        f"Mandatory parameter '{param_name}' missing for tool '{self.name}'"
                    )
                return False
        return True


class MyScrapeWebsiteTool(MyTool):
    def __init__(self, tool_id=None, website_url=None):
        parameters = {'website_url': {'mandatory': False}}
        super().__init__(tool_id, t('tool.scrape_website'), t('tool.scrape_website_desc'), parameters, website_url=website_url)

    def create_tool(self) -> ScrapeWebsiteTool:
        return ScrapeWebsiteTool(self.parameters.get('website_url') if self.parameters.get('website_url') else None)


class MyFileReadTool(MyTool):
    def __init__(self, tool_id=None, file_path=None):
        parameters = {'file_path': {'mandatory': False}}
        super().__init__(tool_id, t('tool.file_read'), t('tool.file_read_desc'), parameters, file_path=file_path)

    def create_tool(self) -> FileReadTool:
        return FileReadTool(self.parameters.get('file_path') if self.parameters.get('file_path') else None)


class MyDirectorySearchTool(MyTool):
    def __init__(self, tool_id=None, directory=None):
        parameters = {'directory': {'mandatory': False}}
        super().__init__(tool_id, t('tool.directory_search'), t('tool.directory_search_desc'), parameters, directory_path=directory)

    def create_tool(self) -> DirectorySearchTool:
        return DirectorySearchTool(self.parameters.get('directory') if self.parameters.get('directory') else None)


class MyDirectoryReadTool(MyTool):
    def __init__(self, tool_id=None, directory_contents=None):
        parameters = {'directory_contents': {'mandatory': True}}
        super().__init__(tool_id, t('tool.directory_read'), t('tool.directory_read_desc'), parameters, directory_contents=directory_contents)

    def create_tool(self) -> DirectoryReadTool:
        return DirectoryReadTool(self.parameters.get('directory_contents'))


class MyCodeDocsSearchTool(MyTool):
    def __init__(self, tool_id=None, code_docs=None):
        parameters = {'code_docs': {'mandatory': False}}
        super().__init__(tool_id, t('tool.code_docs_search'), t('tool.code_docs_search_desc'), parameters, code_docs=code_docs)

    def create_tool(self) -> CodeDocsSearchTool:
        return CodeDocsSearchTool(self.parameters.get('code_docs') if self.parameters.get('code_docs') else None)


class MyYoutubeVideoSearchTool(MyTool):
    def __init__(self, tool_id=None, youtube_video_url=None):
        parameters = {'youtube_video_url': {'mandatory': False}}
        super().__init__(tool_id, t('tool.youtube_video_search'), t('tool.youtube_video_search_desc'), parameters, youtube_video_url=youtube_video_url)

    def create_tool(self) -> YoutubeVideoSearchTool:
        return YoutubeVideoSearchTool(self.parameters.get('youtube_video_url') if self.parameters.get('youtube_video_url') else None)


class MySerperDevTool(MyTool):
    def __init__(self, tool_id=None, SERPER_API_KEY=None):
        parameters = {'SERPER_API_KEY': {'mandatory': True}}
        super().__init__(tool_id, t('tool.serper_dev'), t('tool.serper_dev_desc'), parameters)

    def create_tool(self) -> SerperDevTool:
        os.environ['SERPER_API_KEY'] = self.parameters.get('SERPER_API_KEY')
        return SerperDevTool()


class MyYoutubeChannelSearchTool(MyTool):
    def __init__(self, tool_id=None, youtube_channel_handle=None):
        parameters = {'youtube_channel_handle': {'mandatory': False}}
        super().__init__(tool_id, t('tool.youtube_channel_search'), t('tool.youtube_channel_search_desc'), parameters, youtube_channel_handle=youtube_channel_handle)

    def create_tool(self) -> YoutubeChannelSearchTool:
        return YoutubeChannelSearchTool(self.parameters.get('youtube_channel_handle') if self.parameters.get('youtube_channel_handle') else None)


class MyWebsiteSearchTool(MyTool):
    def __init__(self, tool_id=None, website=None):
        parameters = {'website': {'mandatory': False}}
        super().__init__(tool_id, t('tool.website_search'), t('tool.website_search_desc'), parameters, website=website)

    def create_tool(self) -> WebsiteSearchTool:
        return WebsiteSearchTool(self.parameters.get('website') if self.parameters.get('website') else None)


class MyCSVSearchTool(MyTool):
    def __init__(self, tool_id=None, csv=None):
        parameters = {'csv': {'mandatory': False}}
        super().__init__(tool_id, t('tool.csv_search'), t('tool.csv_search_desc'), parameters, csv=csv)

    def create_tool(self) -> CSVSearchTool:
        return CSVSearchTool(csv=self.parameters.get('csv') if self.parameters.get('csv') else None)


class MyDocxSearchTool(MyTool):
    def __init__(self, tool_id=None, docx=None):
        parameters = {'docx': {'mandatory': False}}
        super().__init__(tool_id, t('tool.docx_search'), t('tool.docx_search_desc'), parameters, docx=docx)

    def create_tool(self) -> DOCXSearchTool:
        return DOCXSearchTool(docx=self.parameters.get('docx') if self.parameters.get('docx') else None)


class MyEXASearchTool(MyTool):
    def __init__(self, tool_id=None, EXA_API_KEY=None):
        parameters = {'EXA_API_KEY': {'mandatory': True}}
        super().__init__(tool_id, t('tool.exa_search'), t('tool.exa_search_desc'), parameters, EXA_API_KEY=EXA_API_KEY)

    def create_tool(self) -> EXASearchTool:
        os.environ['EXA_API_KEY'] = self.parameters.get('EXA_API_KEY')
        return EXASearchTool()


class MyGithubSearchTool(MyTool):
    def __init__(self, tool_id=None, github_repo=None, gh_token=None, content_types=None):
        parameters = {
            'github_repo': {'mandatory': False},
            'gh_token': {'mandatory': True},
            'content_types': {'mandatory': False}
        }
        super().__init__(tool_id, t('tool.github_search'), t('tool.github_search_desc'), parameters, github_repo=github_repo, gh_token=gh_token, content_types=content_types)

    def create_tool(self) -> GithubSearchTool:
        return GithubSearchTool(
            github_repo=self.parameters.get('github_repo') if self.parameters.get('github_repo') else None,
            gh_token=self.parameters.get('gh_token'),
            content_types=self.parameters.get('search_query').split(",") if self.parameters.get('search_query') else ["code", "repo", "pr", "issue"]
        )


class MyJSONSearchTool(MyTool):
    def __init__(self, tool_id=None, json_path=None):
        parameters = {'json_path': {'mandatory': False}}
        super().__init__(tool_id, t('tool.json_search'), t('tool.json_search_desc'), parameters, json_path=json_path)

    def create_tool(self) -> JSONSearchTool:
        return JSONSearchTool(json_path=self.parameters.get('json_path') if self.parameters.get('json_path') else None)


class MyMDXSearchTool(MyTool):
    def __init__(self, tool_id=None, mdx=None):
        parameters = {'mdx': {'mandatory': False}}
        super().__init__(tool_id, t('tool.mdx_search'), t('tool.mdx_search_desc'), parameters, mdx=mdx)

    def create_tool(self) -> MDXSearchTool:
        return MDXSearchTool(mdx=self.parameters.get('mdx') if self.parameters.get('mdx') else None)


class MyPDFSearchTool(MyTool):
    def __init__(self, tool_id=None, pdf=None):
        parameters = {'pdf': {'mandatory': False}}
        super().__init__(tool_id, t('tool.pdf_search'), t('tool.pdf_search_desc'), parameters, pdf=pdf)

    def create_tool(self) -> PDFSearchTool:
        return PDFSearchTool(self.parameters.get('pdf') if self.parameters.get('pdf') else None)


class MySeleniumScrapingTool(MyTool):
    def __init__(self, tool_id=None, website_url=None, css_element=None, cookie=None, wait_time=None):
        parameters = {
            'website_url': {'mandatory': False},
            'css_element': {'mandatory': False},
            'cookie': {'mandatory': False},
            'wait_time': {'mandatory': False}
        }
        super().__init__(
            tool_id,
            t('tool.selenium_scraping'),
            t('tool.selenium_scraping_desc'),
            parameters,
            website_url=website_url,
            css_element=css_element,
            cookie=cookie,
            wait_time=wait_time
        )

    def create_tool(self) -> SeleniumScrapingTool:
        cookie_arrayofdicts = [{k: v} for k, v in (item.strip('{}').split(':') for item in self.parameters.get('cookie', '').split(','))] if self.parameters.get('cookie') else None
        return SeleniumScrapingTool(
            website_url=self.parameters.get('website_url') if self.parameters.get('website_url') else None,
            css_element=self.parameters.get('css_element').split(',') if self.parameters.get('css_element') else None,
            cookie=cookie_arrayofdicts,
            wait_time=self.parameters.get('wait_time') if self.parameters.get('wait_time') else 10
        )


class MyTXTSearchTool(MyTool):
    def __init__(self, tool_id=None, txt=None):
        parameters = {'txt': {'mandatory': False}}
        super().__init__(tool_id, t('tool.txt_search'), t('tool.txt_search_desc'), parameters, txt=txt)

    def create_tool(self) -> TXTSearchTool:
        return TXTSearchTool(self.parameters.get('txt'))


class MyScrapeElementFromWebsiteTool(MyTool):
    def __init__(self, tool_id=None, website_url=None, css_element=None, cookie=None):
        parameters = {
            'website_url': {'mandatory': False},
            'css_element': {'mandatory': False},
            'cookie': {'mandatory': False}
        }
        super().__init__(
            tool_id,
            t('tool.scrape_element_from_website'),
            t('tool.scrape_element_from_website_desc'),
            parameters,
            website_url=website_url,
            css_element=css_element,
            cookie=cookie
        )

    def create_tool(self) -> ScrapeElementFromWebsiteTool:
        cookie_arrayofdicts = [{k: v} for k, v in (item.strip('{}').split(':') for item in self.parameters.get('cookie', '').split(','))] if self.parameters.get('cookie') else None
        return ScrapeElementFromWebsiteTool(
            website_url=self.parameters.get('website_url') if self.parameters.get('website_url') else None,
            css_element=self.parameters.get('css_element').split(",") if self.parameters.get('css_element') else None,
            cookie=cookie_arrayofdicts
        )


class MyYahooFinanceNewsTool(MyTool):
    def __init__(self, tool_id=None):
        parameters = {}
        super().__init__(tool_id, t('tool.yahoo_finance_news'), t('tool.yahoo_finance_news_desc'), parameters)

    def create_tool(self) -> YahooFinanceNewsTool:
        return YahooFinanceNewsTool()


class MyCustomApiTool(MyTool):
    def __init__(self, tool_id=None, base_url=None, headers=None, query_params=None):
        parameters = {
            'base_url': {'mandatory': False},
            'headers': {'mandatory': False},
            'query_params': {'mandatory': False}
        }
        super().__init__(tool_id, t('tool.custom_api'), t('tool.custom_api_desc'), parameters, base_url=base_url, headers=headers, query_params=query_params)

    def create_tool(self) -> CustomApiTool:
        return CustomApiTool(
            base_url=self.parameters.get('base_url') if self.parameters.get('base_url') else None,
            headers=eval(self.parameters.get('headers')) if self.parameters.get('headers') else None,
            query_params=self.parameters.get('query_params') if self.parameters.get('query_params') else None
        )


class MyCustomFileWriteTool(MyTool):
    def __init__(self, tool_id=None, base_folder=None, filename=None):
        parameters = {
            'base_folder': {'mandatory': True},
            'filename': {'mandatory': False}
        }
        super().__init__(tool_id, t('tool.custom_file_write'), t('tool.custom_file_write_desc'), parameters, base_folder=base_folder, filename=filename)

    def create_tool(self) -> CustomFileWriteTool:
        return CustomFileWriteTool(
            base_folder=self.parameters.get('base_folder') if self.parameters.get('base_folder') else "workspace",
            filename=self.parameters.get('filename') if self.parameters.get('filename') else None
        )


class MyDuckDuckGoSearchTool(MyTool):
    def __init__(self, tool_id=None):
        parameters = {}
        super().__init__(tool_id, t('tool.duckduckgo_search'), t('tool.duckduckgo_search_desc'), parameters)

    def create_tool(self) -> DuckDuckGoSearchTool:
        return DuckDuckGoSearchTool()


class MyCodeInterpreterTool(MyTool):
    def __init__(self, tool_id=None):
        parameters = {}
        super().__init__(tool_id, t('tool.code_interpreter'), t('tool.code_interpreter_desc'), parameters)

    def create_tool(self) -> CodeInterpreterTool:
        return CodeInterpreterTool()


class MyCustomCodeInterpreterTool(MyTool):
    def __init__(self, tool_id=None, workspace_dir=None):
        parameters = {'workspace_dir': {'mandatory': False}}
        super().__init__(tool_id, t('tool.custom_code_interpreter'), t('tool.custom_code_interpreter_desc'), parameters, workspace_dir=workspace_dir)

    def create_tool(self) -> CustomCodeInterpreterTool:
        return CustomCodeInterpreterTool(workspace_dir=self.parameters.get('workspace_dir') if self.parameters.get('workspace_dir') else "workspace")


class MyCSVSearchToolEnhanced(MyTool):
    def __init__(self, tool_id=None, csv=None):
        parameters = {'csv': {'mandatory': False}}
        super().__init__(tool_id, t('tool.csv_search_enhanced'), t('tool.csv_search_enhanced_desc'), parameters, csv=csv)

    def create_tool(self) -> CSVSearchToolEnhanced:
        return CSVSearchToolEnhanced(csv=self.parameters.get('csv') if self.parameters.get('csv') else None)


class MyScrapeWebsiteToolEnhanced(MyTool):
    def __init__(self, tool_id=None, website_url=None, cookies=None, show_urls=None, css_selector=None):
        parameters = {
            'website_url': {'mandatory': False},
            'cookies': {'mandatory': False},
            'show_urls': {'mandatory': False},
            'css_selector': {'mandatory': False}
        }
        super().__init__(tool_id, t('tool.scrape_website_enhanced'), t('tool.scrape_website_enhanced_desc'), parameters, website_url=website_url, cookies=cookies, show_urls=show_urls, css_selector=css_selector)

    def create_tool(self) -> ScrapeWebsiteToolEnhanced:
        return ScrapeWebsiteToolEnhanced(
            website_url=self.parameters.get('website_url') if self.parameters.get('website_url') else None,
            cookies=self.parameters.get('cookies') if self.parameters.get('cookies') else None,
            show_urls=self.parameters.get('show_urls') if self.parameters.get('show_urls') else False,
            css_selector=self.parameters.get('css_selector') if self.parameters.get('css_selector') else None
        )


# ── SearXNG Meta Search Tool ──
class SearXNGSearchTool:
    """Custom wrapper for SearXNG meta search endpoint."""
    def __init__(self, base_url="http://searxng:8080"):
        self.base_url = base_url.rstrip('/')

    def _run(self, query: str) -> str:
        import urllib.request, urllib.parse, json
        url = f"{self.base_url}/search?q={urllib.parse.quote(query)}&format=json"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'ShizoAI-Agent/1.0',
            'Accept': 'application/json'
        })
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read().decode())
                results = data.get('results', [])
                out = []
                for res in results[:5]:
                    title = res.get('title', 'no title')
                    link = res.get('url', 'no url')
                    content = res.get('content', 'no content')[:300]
                    out.append(f"- {title}: {link}\n  {content}")
                return "\n".join(out) if out else "No search results found."
        except Exception as e:
            return f"Search failed: {str(e)}"

    def run(self, query: str) -> str:
        return self._run(query)


class MySearXNGSearchTool(MyTool):
    def __init__(self, tool_id=None, base_url=None):
        parameters = {'base_url': {'mandatory': False}}
        super().__init__(
            tool_id,
            t('tool.searxng_search', default='SearXNG Search'),
            t('tool.searxng_search_desc', default='Search the web via SearXNG meta search engine'),
            parameters,
            base_url=base_url
        )

    def create_tool(self):
        url = self.parameters.get('base_url') or 'http://searxng:8080'
        return SearXNGSearchTool(base_url=url)


class MyScrapflyScrapeWebsiteTool(MyTool):
    def __init__(self, tool_id=None, api_key=None):
        parameters = {'api_key': {'mandatory': False}}
        super().__init__(tool_id, t('tool.scrapfly_scrape_website'), t('tool.scrapfly_scrape_website_desc'), parameters, api_key=api_key)

    def create_tool(self) -> ScrapflyScrapeWebsiteTool:
        api_key = self.parameters.get('api_key') or os.getenv('SCRAPFLY_API_KEY')
        if not api_key:
            raise ValueError("Scrapfly API key not provided and not set in .env file (SCRAPFLY_API_KEY)")
        return ScrapflyScrapeWebsiteTool(api_key=api_key)


# Register all tools here
TOOL_CLASSES = {
    'SearXNGSearchTool': MySearXNGSearchTool,
    'DuckDuckGoSearchTool': MyDuckDuckGoSearchTool,
    'SerperDevTool': MySerperDevTool,
    'WebsiteSearchTool': MyWebsiteSearchTool,
    'ScrapeWebsiteTool': MyScrapeWebsiteTool,
    'ScrapeWebsiteToolEnhanced': MyScrapeWebsiteToolEnhanced,
    'ScrapflyScrapeWebsiteTool': MyScrapflyScrapeWebsiteTool,

    'SeleniumScrapingTool': MySeleniumScrapingTool,
    'ScrapeElementFromWebsiteTool': MyScrapeElementFromWebsiteTool,
    'CustomApiTool': MyCustomApiTool,
    'CodeInterpreterTool': MyCodeInterpreterTool,
    'CustomCodeInterpreterTool': MyCustomCodeInterpreterTool,
    'FileReadTool': MyFileReadTool,
    'CustomFileWriteTool': MyCustomFileWriteTool,
    'DirectorySearchTool': MyDirectorySearchTool,
    'DirectoryReadTool': MyDirectoryReadTool,

    'YoutubeVideoSearchTool': MyYoutubeVideoSearchTool,
    'YoutubeChannelSearchTool': MyYoutubeChannelSearchTool,
    'GithubSearchTool': MyGithubSearchTool,
    'CodeDocsSearchTool': MyCodeDocsSearchTool,
    'YahooFinanceNewsTool': MyYahooFinanceNewsTool,

    'TXTSearchTool': MyTXTSearchTool,
    'CSVSearchTool': MyCSVSearchTool,
    'CSVSearchToolEnhanced': MyCSVSearchToolEnhanced,
    'DOCXSearchTool': MyDocxSearchTool,
    'EXASearchTool': MyEXASearchTool,
    'JSONSearchTool': MyJSONSearchTool,
    'MDXSearchTool': MyMDXSearchTool,
    'PDFSearchTool': MyPDFSearchTool,
}
