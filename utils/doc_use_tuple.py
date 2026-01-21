coding = 'utf8'

import re
import json

def replaceCharEntity(htmlstr):
    CHAR_ENTITIES = {'nbsp': ' ', '160': ' ',
                     'lt': '<', '60': '<',
                     'gt': '>', '62': '>',
                     'amp': '&', '38': '&',
                     'quot': '"', '34': '"', }
    re_charEntity = re.compile(r'&#?(?P<name>\w+);')
    sz = re_charEntity.search(htmlstr)
    while sz:
        entity = sz.group()
        key = sz.group('name')
        try:
            htmlstr = re_charEntity.sub(CHAR_ENTITIES[key], htmlstr, 1)
            sz = re_charEntity.search(htmlstr)
        except KeyError:
            htmlstr = re_charEntity.sub('', htmlstr, 1)
            sz = re_charEntity.search(htmlstr)
    return htmlstr


def filter_tags(htmlstr):
    re_nav = re.compile('<nav.+</nav>')
    re_cdata = re.compile('//<!\[CDATA\[.*//\]\]>', re.DOTALL)
    re_script = re.compile(
        '<\s*script[^>]*>.*?<\s*/\s*script\s*>', re.DOTALL | re.I)
    re_style = re.compile(
        '<\s*style[^>]*>.*?<\s*/\s*style\s*>', re.DOTALL | re.I)
    re_textarea = re.compile(
        '<\s*textarea[^>]*>.*?<\s*/\s*textarea\s*>', re.DOTALL | re.I)
    re_br = re.compile('<br\s*?/?>')
    re_h = re.compile('</?\w+.*?>', re.DOTALL)
    re_comment = re.compile('<!--.*?-->', re.DOTALL)
    re_space = re.compile(' +')
    s = re_cdata.sub('', htmlstr)
    s = re_nav.sub('', s)
    s = re_script.sub('', s)
    s = re_style.sub('', s)
    s = re_textarea.sub('', s)
    s = re_br.sub('', s)
    s = re_h.sub('', s)
    s = re_comment.sub('', s)
    s = re.sub('\\t', '', s)
    s = re.sub(' ', '', s)
    s = re.sub('\\n', '', s)
    s = re_space.sub(' ', s)
    s = replaceCharEntity(s)
    return s
def get_doc_use_tuple(task_list):
    tuple_list = []
    return tuple_list


def get_doc_use_tuple_from_KDD_json(task_list):
    with open("data/KDD_v7.json", 'r', encoding='utf-8') as file:
        data_new = json.load(file)
    tuple_list = []
    for query_key in data_new:
        task_details = data_new[query_key]
        if str(task_details["task_id"]) in task_list:
            user_id = task_details["studentID"]
            feature_id = task_details["feature_id"]
            tuple_list_query = []
            for action in task_details["action_clicks"]:
                no_screenshot = True
                try:
                    content = filter_tags(action["content"]).strip()
                except:
                    content = " "
                filtered_text = content.replace('{', '').replace('}', '').replace('[', '').replace(']', '')
                title = ""
                snippet = filtered_text.split("推荐您")[0]
                try:
                    tuple_list_query.append((
                        filtered_text,
                        action["usefulness_score"],
                        query_key.split("_")[0],
                        str(task_details["task_id"]),
                        str(task_details["query_sat"]),
                        user_id,
                        feature_id,
                        action["content_rank"].split("_")[1],
                        int(action["click_time"]),
                        int(action["time_diff"])*1000,
                        no_screenshot,
                        title,
                        snippet
                    ))
                except:
                    pass
            sorted_tuple_list_query = sorted(tuple_list_query, key=lambda x: x[-5])
            his_now = ""
            order=-1
            for item in sorted_tuple_list_query:
                order+=1
                item_list = list(item)
                item_list[8] = order
                item=tuple(item_list)
                tuple_list.append(item[:-3] + (his_now,))
                his_now += "\n"
                his_now += item[-1]
    return tuple_list

