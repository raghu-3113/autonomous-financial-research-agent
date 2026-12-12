from tools.financial_api import get_company_info, get_company_news, get_stock_price
from tools.sec_tool import get_sec_filings

TOOLS = {
    "stock_price": get_stock_price,
    "company_info": get_company_info,
    "company_news": get_company_news,
    "sec_filings": get_sec_filings,
}
