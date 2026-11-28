"""用例执行与断言。"""

import re
import time

import requests
from requests import RequestException

#r表示忽略后面的转义字符\，使用原字符串，正则表达式中：$、{、}都是有特殊含义的元字符，所以必须用转义字符表示别的含义，\w表示字母、数字、下划线，+表示一个或多个
_VAR_PATTERN = re.compile(r"\$\{(\w+)\}")


class Result:
    """单条用例的执行结果。"""

    def __init__(self, name, passed, status_code=None, elapsed_ms=None, error=None):
        self.name = name
        self.passed = passed
        self.status_code = status_code
        self.elapsed_ms = elapsed_ms
        self.error = error

    def __repr__(self):
        return f"Result(name={self.name!r}, passed={self.passed!r}, error={self.error!r})"


def substitute(text, variables):
    """把 ${name} 替换为变量值；未定义的变量原样保留。"""

    #这两行是防御性编程特有的写法，通常出现在处理字符串的函数开头，isinstance(text,str),判断text是不是str类型，如果不是，直接返回
    if not isinstance(text, str):
        return text

    #下面是只对字符串的处理，.sub是字符串特有的正则函数
    return _VAR_PATTERN.sub(lambda m: str(variables.get(m.group(1), m.group(0))), text)


#在发送请求之前，把用例配置（如 YAML）里的占位符（如 ${token}）替换成全局变量池里的真实值。
def substitute_obj(obj, variables):
    """递归替换 dict / list 里的占位符。"""
    if isinstance(obj, dict):
        return {k: substitute_obj(v, variables) for k, v in obj.items()}
    if isinstance(obj, list):
        return [substitute_obj(v, variables) for v in obj]
    return substitute(obj, variables)

#在收到响应之后，根据你配置的路径（如 data.token），从返回的 JSON 里把值挖出来，存进全局变量池，供后续用例使用。
def lookup(payload, path):
    if not isinstance(path,str):
        return None
    if not path.startswith("$"):
        return payload.get(path) if isinstance(payload,dict) else None
    node = payload
    for part in path.lstrip("$").lstrip(".").split("."):
        if not part:
            continue
        if "[" in part:
            name,index = part.split("[",1)
            index = int(index.rstrip("]"))
            if name:
                node = node.get(name) if isinstance(node,dict) else None
            if isinstance(node,list) and -len(node)<=index < len(node):
                node = node[index]
            else:
                node = None
        else:
            node = node.get(part) if isinstance(node, dict) else None
        if node is None:
            return None
    return node

# def lookup(payload, path):
#     """极简取值：支持 $ 开头与 a.b / a[0].b 形式的路径。"""
#     #防御性语句，确保了只有合法的字符串路径才能进入后续的解析逻辑
#     if not isinstance(path, str):
#         return None
#
#     #安全提取器，处理不以$开头的path,如payload={"name":"zhangsan"}，path=“name”，遇到字典提取键值或者遇到非字典直接返回NONE，防止程序崩溃
#     if not path.startswith("$"):
#         return payload.get(path) if isinstance(payload, dict) else None  #playload接收接口返回的完整 JSON 数据
#
#     node = payload
#     #解析两种格式的路径$.data.user,$.data[0].user
#     #path.lstrip("字符")去掉path开头的特定字符，xx.split(".")遇到一个.就分隔出一个字符串，分隔出一个字符串列表
#     for part in path.lstrip("$").lstrip(".").split("."):
#         #如果切分出了空字符串，直接跳过
#         if not part:
#             continue
#
#         #处理带索引data[0]格式的字符串
#         if "[" in part:
#
#             #以“[”为分隔符，分隔出键名和索引，1 代表最大分割次数
#             name, index = part.split("[", 1)
#             #去掉索引右侧的“]”
#             index = int(index.rstrip("]"))
#
#             #键名不为空，且为字典，则取出键值
#             if name:
#                 node = node.get(name) if isinstance(node, dict) else None
#
#             #取出的键值为列表，且索引在正确范围，则查找索引对应的值
#             if isinstance(node, list) and -len(node) <= index < len(node):
#                 node = node[index]
#             else:
#                 node = None
#
#         #处理普通字典路径
#         else:
#             node = node.get(part) if isinstance(node, dict) else None
#
#         #快速失败设计，只要有一层找不到，就直接返回，避免后面调用NONE.xxx崩溃
#         if node is None:
#             return None
#     return node


# def check_one(case, session=None, variables=None, timeout=10):
#     """执行单条用例，返回 (Result, 提取到的变量)。"""
#     """无条件地把所有校验步骤都跑一遍，变量提取、字段校验都是流程里的固定步骤，而每个步骤内部又各自判断"这条用例配没配这个字段，靠"配置字段存在与否 + or {}/or [] 兜底"来决定这一步是真干活还是空跑"""
#
#     #session是一个会话，如果传入了会话，则用传入的，保证上下文用的是同一个会话，自动共享TCP连接、共享headers、Cookie 和登录态，实现业务链路的顺畅跑通，如果没有，新建一个
#     #当测试“登录 -> 查订单 -> 取消订单”这种有严格先后依赖的业务流时，外部测试套件（TestSuite）会提前创建一个全局的 session，并依次传给每个 check_one
#     session = session if session is not None else requests.Session()
#     variables = variables or {}  #兼容没有变量的接口，同时后面调用substitude(case["url"],variables),避免替换函数把varables替换为None，用None找键对值而报
#
#     url = substitute(case["url"], variables)
#     headers = substitute_obj(case.get("headers") or {}, variables)
#     body = substitute_obj(case.get("json"), variables)
#     expected_status = case.get("expect_status", 200) #必填项需要用索引找，没填就会抛出异常，选填项比如这个，就用get，没填有兜底：200
#
#     started = time.perf_counter()#记录请求发起前的起始时间戳
#     try:
#         response = session.request(
#             method=str(case.get("method", "GET")).upper(),
#             url=url,
#             headers=headers or None,
#             json=body,
#             timeout=timeout,
#         )
#
#     except requests.RequestException as exc:
#         elapsed = round((time.perf_counter() - started) * 1000, 2)
#         #请求发生网络异常，无状态码返回，业务链路断裂，返回一个空字典 {}，告诉上层调用者：“这条用例失败了，没有任何变量可以传递给下一步
#         return Result(case["name"], False, elapsed_ms=elapsed, error=f"请求异常: {exc}"), {}
#
#     elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
#
#     reasons = []
#     #对比实际返回的状态码与预期是否一致
#     if response.status_code != expected_status:
#         reasons.append(f"状态码 {response.status_code} != 期望 {expected_status}")
#
#     #从用例配置中获取 expect_json_contains 字典，.get() 配合 or {} 的防御性写法，因为不是所有接口都需要校验 JSON 字段（比如有些接口只校验状态码），不填则默认为空字典
#     expect_fields = case.get("expect_json_contains") or {}#or {}防止在 if 外面某处误用 expect_fields.items()，那时 None 会崩
#
#     #请求成功，将配置中的预期结果和实际请求结果的变量进行比对，比对一致，则不用追加reasons，不一致，则追加reasons
#     if expect_fields:
#         payload = _safe_json(response)
#         if payload is None:
#             reasons.append("响应不是合法 JSON，无法校验字段")
#         else:
#             for key, expected in expect_fields.items():
#                 actual = lookup(payload, key)
#                 if actual != expected:
#                     reasons.append(f"字段 {key} 实际 {actual!r} != 期望 {expected!r}")
#
#     #提取response中的变量，供后续接口使用
#     extracted = {}
#     for name, path in (case.get("extract") or {}).items():
#         payload = _safe_json(response)
#         extracted[name] = lookup(payload, path) if payload is not None else None
#
#     return (
#         Result(
#             case["name"],
#             not reasons,#在之前的断言步骤中，只要有任何一项校验失败，就会往 reasons 列表里追加错误信息，如果 reasons 为空列表 []，not reasons 就是 True，表示测试通过
#             status_code=response.status_code,
#             elapsed_ms=elapsed_ms,
#             error="; ".join(reasons) or None,#将 reasons 列表中的所有错误信息用分号 ; 拼接成一个字符串。如果 reasons 为空（即测试通过），"; ".join([]) 会返回空字符串 ""，此时 or None 会将空字符串转换为 None，保证 error 字段在没有错误时是 None 而不是空字符串，语义更清晰
#         ),
#         extracted,#包含从当前接口响应中提取的变量（如 {"token": "abc123"}），供上层调用者存入全局上下文，传递给后续接口使用
#     )


def check_one(case,session=None,variables=None,timeout=10):
    session = session if session is not None else requests.Session()
    variables = variables or {}

    name = case["name"]
    url = case["url"]
    headers = case.get("headers") or None
    body = case.get("json")

    #替换请求头和请求体中的占位符
    url = substitute(url, variables)
    headers = substitute_obj(headers or {}, variables)
    body = substitute_obj(body, variables)

    started_time = time.perf_counter()
    try:
        response = session.request(method=str(case.get("method","GET")).upper(),url=url,headers=headers,json=body,timeout=timeout)
    except requests.RequestException as exc:
        elapsed_ms = (time.perf_counter()-started_time)*1000
        return (Result(name,False,elapsed_ms=elapsed_ms,error=f"网络请求错误{exc}"),{})

    elapsed_ms = (time.perf_counter() - started_time) * 1000
    reasons = []
    #请求通过，获取响应体并json化，然后比对状态码
    payload = _safe_json(response)
    expect_status = case.get("expect_status")
    if response.status_code!=expect_status:
        reasons.append(f"错误，状态码实际{response.status_code}与预期{expect_status}不一致")

    #获取配置中的变量，去跟repsonse对应变量（如果有值）比较是否一致
    expect_fields = case.get("expect_json_contains") or {}
    if expect_fields: #有配置
        if payload is None:  #有配置，但格式不为json
            reasons.append("响应不是合法Json，无法校验字段")
        else:
            for key,expect in expect_fields.items():
                actual = lookup(payload, key)
                if expect != actual:
                    reasons.append(f"关键字{key}预期{expect}与实际{actual}不一致")

    extract = {}
    #提取需要的额外变量，供后续接口使用
    for var_name,path in (case.get("extract") or {}).items():
        value = lookup(payload, path)
        extract[var_name]=value

    return (Result(name,not reasons,response.status_code,elapsed_ms=elapsed_ms,error=";".join(reasons) or None),extract)

def run_all(cases, session=None, timeout=10):
    """按顺序执行全部用例，并把前序用例提取的变量传给后续用例。"""

    #如果外部传入了 session 就复用，否则新建一个.复用意味着如果第一条用例登录后服务端下发了 Cookie，后续用例会自动携带，无需手动管理。同时，复用底层 TCP 连接能显著提升批量执行的性能。
    session = session if session is not None else requests.Session()
    variables = {}#实现接口依赖的关键容器。第 1 条用例提取的 token 会存进来，第 2 条用例执行前会从这里面取出来替换 ${token}
    results = []
    for case in cases:
        result, extracted = check_one(case, session=session, variables=variables, timeout=timeout)

        #if v is not None 的过滤机制，保证了即使某条用例提取变量失败，也不会导致后续所有用例因为变量被污染成 None 而连锁崩溃
        variables.update({k: v for k, v in extracted.items() if v is not None})  #extracted.items()：拿到当前用例提取出的变量，variables.update(...)：将新提取的变量合并进全局变量池，供后续用例使用。
        results.append(result)#将每条用例的 Result 对象收集到列表中，最终统一返回
    return results


def _safe_json(response):
    try:
        return response.json()
    except ValueError:
        return None
