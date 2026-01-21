import random
import logging
import re
import os
logging.basicConfig(level=logging.ERROR)
import argparse
from yacs.config import CfgNode
import asyncio
from more_itertools import chunked
from collections import defaultdict
import pandas as pd
from tqdm import tqdm
import json
from utils.new_data_loader import AbsDataloader
import math
from agents.data import Data
from utils.new_file_utils import load_jsonl, get_num_lines, check_file_and_mkdir_for_save, save_jsonl, DataItem_Anonymous_company
from utils.new_data_prompt import GPT3FewShotSamplingPrompt
from agents.recagent import Agent

class GPT3TextCLS(object):
    def __init__(self, config: CfgNode,log_interval: int = 50):
        self.config = config
        self.prompt = GPT3FewShotSamplingPrompt()
        print("aaa")
        self.dataloader = AbsDataloader()
        self.log_interval = log_interval
        os.environ["OPENAI_API_KEY"] = self.config["api_keys"][0]
        self.data = Data(self.config)
        self.model = Agent()
        self.df = self.existing_behavior_feature()

    def existing_behavior_feature(self):
        columns_to_read = [
             'query_id', 'expo_num_qc', 'max_clk_pos', 'max_clk_pos', 'click_num', 'a_duration',
            'b_duration', 'c_duration', 'last_clk_pos' 'final_label'
        ]# more than 200
        file_path = './data'
        sheet_name = 'sheet1'
        data = pd.read_excel(file_path, sheet_name=sheet_name, usecols=columns_to_read)
        return data

    def load_text_file(self, file_path):
        with open(file_path, 'r', encoding='utf-8') as file:
            lines = file.readlines()
        filtered_lines = [line.strip() for line in lines]
        return filtered_lines

    def doc_to_query_jsonl(self,  step1_prompt_data_path: str):
        saved_result_path = os.path.join(self.config["save_log_dir"], "query_test_input.jsonl")
        check_file_and_mkdir_for_save(saved_result_path, file_suffix=".jsonl")
        data_item_lst = load_jsonl(step1_prompt_data_path)

        batches = defaultdict(list)
        for item in data_item_lst:
            batches[str(item['query_id'])].append(item)

        all_batch_prompt_text = []
        def format_document(items, query_text):
            query_str = items[0].get("query_str", "none")
            clicked_docs_info = []
            for item in items:
                clicked_docs_info.append({
                    "position": int(item.get("serp_id", "none")) + 1,
                    "text": item.get("text", "none"),
                    "dwell_time": round(float(item.get("dwell_time", 0)) / 1000, 1)
                })
            query_text += (f"\"以下的内容是查询的过程：用户提交查询<{query_str}>，在搜索引擎响应后，")
            for idx, doc_info in enumerate(clicked_docs_info):
                query_text += (
                    f"用户的第{idx + 1}次点击选择了第{doc_info['position']}个位置的搜索结果，"
                    f"这个搜索结果的标题和摘要是:<{doc_info['text'][:50]}>，"
                    f"用户阅读了{doc_info['dwell_time']}秒。"
                )
            query_text += "然后，用户结束了本次query。\""
            return query_text

        def get_frequency_description(query_tag):
            if query_tag == 'low_freq':
                return "该查询的搜索频率较低，"
            elif query_tag == 'high_freq':
                return "该查询的搜索频率较高，"
            else:
                return ""

        def query_level_feature(item):
            if item['search_demand'] == "satisfy_ala":
                search_demand = "极致满足卡片结果"
            elif item['search_demand'] == "otherala":
                search_demand = "卡片结果"
            elif item['search_demand'] == "normal":
                search_demand = "自然结果"
            else:
                search_demand = item['search_demand']
            frequency_description = get_frequency_description(item['query_freq'])

            session_end_text = "这是整个搜索会话的最后一个查询。"\
                    if str(item['next_query'])=="nan" else f"这不是整个搜索会话的最后一个查询，搜索者接下来的一个查询是“{item['next_query']}”"
            ex_str = (f"{frequency_description}" + f"搜索引擎展示了{search_demand}。" +
                      f"该查询属于“{item['industry_category']}”行业分类。" +
                      f"此次查询的主要意图为“{item['search_intent']}”，行业属于“{item['primary_category']}”中的“{item['secondary_category']}”。" + session_end_text
                      )
            query_text = (
                f"1）这是本次query的上下文信息：用户在本次query中提交查询<{item['query_str']}>。\n"
                f"用户在本次query中的总点击次数为{int(item['total_clicks_number'])}次。\n"
                f"用户在本次query中的最大浏览深度是 {int(item['expo_num_qc'])}位。\n"
                f"用户点击的最大位置为第{int(item['max_clicked_rank'])}位。\n"
                f"用户在本次query上的总停留时间为{round(item['duration_all'] , 1)}秒。\n"
                f"搜索者在SERP页面上停留了{item['a_duration']}秒。" +
                f"然后用户结束了本次query。\n"+ex_str +
                f"这是用户本次query的搜索过程：")
            return query_text

        for key_value, batch_data_item in tqdm(batches.items(), total=len(batches), desc="Processing Batches"):
            batch_prompt_text = [
                {"role": "system",
                 "content": "你的任务是衡量数据是否与规则匹配，0是不符合，1是符合。请只输出含有0或1的列表，不要输出其他任何的东西。"}
            ]
            query_text= query_level_feature(batch_data_item[0])

            temp_doc_text = format_document(batch_data_item, query_text)
            query_text = temp_doc_text
            batch_prompt_text.append({"role": "user", "content": query_text})
            query_item = {
                "prompt_text": batch_prompt_text,
                "query_str": batch_data_item[0]["query_str"],
                "query_lebal": batch_data_item[0]["query_lebal"],
                "query_id": batch_data_item[0]["query_id"]}
            all_batch_prompt_text.append(query_item)
        save_jsonl(saved_result_path, all_batch_prompt_text)
        return saved_result_path

    def run_query_pre_results(self, step1_prompt_data_path: str, rule_num, rule: str,config_resume: bool = False):
        saved_result_path = os.path.join(self.config["save_log_dir"], "query_test_output.jsonl")
        if os.path.exists(saved_result_path) and config_resume:
            resume = True
        else:
            resume = False
        resume_offset = 0 if not resume else get_num_lines(saved_result_path)
        check_file_and_mkdir_for_save(saved_result_path, resume=resume, file_suffix=".jsonl")
        data_item_lst = load_jsonl(step1_prompt_data_path, offset=resume_offset)
        writer_mode = "w" if not resume else "a"
        writer_f = open(saved_result_path, writer_mode, encoding='utf-8')
        num_workers = int(self.config['num_agents'])

        for idx, batch_data_item in tqdm(enumerate(chunked(data_item_lst, num_workers)),
                                         total=math.ceil(len(data_item_lst) / num_workers)):
            batch_prompt_text= []
            for i, item in enumerate(batch_data_item):
                for roledict in item["prompt_text"]:
                    if roledict['role'] == 'user':
                        roledict['content'] += " 这是我的规则："+rule+f"注意：以上规则是长度为 {rule_num} 的列表，所以请你给出长度为 {rule_num} 的只含有数字 0 和 1 的列表，例如：{[random.choice([0, 1]) for _ in range(rule_num)]}"
                batch_prompt_text.append(item["prompt_text"])
            api_keys = list(self.config['api_keys'])
            num_agents = int(self.config['num_agents'])
            gpt_returned_results = asyncio.run(self.model.forward(self.config["model_name"], api_keys, num_agents,batch_prompt_text,))
            gpt_returned_text = gpt_returned_results
            gpt_returned_logprobs = len(gpt_returned_results) * [None]
            for data_item, returned_text, returned_logprobs, batch_prompt_text_inputgpt in zip(batch_data_item, gpt_returned_text,
                                                                   gpt_returned_logprobs,batch_prompt_text):
                save_result_item = {"gpt_returned_result": returned_text,
                                    "prompt_text": str(batch_prompt_text_inputgpt),
                                    "query_str": data_item["query_str"],
                                    "query_lebal": data_item["query_lebal"],
                                    "query_id": data_item["query_id"]
                                    }
                writer_f.write(f"{json.dumps(save_result_item,ensure_ascii=False)}\n")
        writer_f.close()
        return saved_result_path
    def jsonalresults_to_csv(self, output_file_path, rule_col):
        gpt_returned_results_with_id = []
        with open(output_file_path, 'r', encoding='utf-8') as file:
            for line in file:
                data = json.loads(line)
                if 'gpt_returned_result' in data and data['gpt_returned_result']:
                    result_str = data['gpt_returned_result'].strip()
                    if result_str:
                        result_str = re.search(r'\[.*?\]', data['gpt_returned_result']).group()
                        result_list = list(map(int, result_str.strip('[]').replace('\\', '').split(',')))
                        query_id = data['query_id']
                        query_lebal = data['query_lebal']
                        result_with_id = [query_id] +[query_lebal] + result_list
                        gpt_returned_results_with_id.append(result_with_id)
        rule_col= ['query_id'] + ['query_lebal'] + rule_col
        gpt_returned_results_with_id_df = pd.DataFrame(gpt_returned_results_with_id, columns= rule_col)
        return gpt_returned_results_with_id_df
    def process_gpt_returned_result(self, text):
        context_pattern = r'<上下文因素>(.*?)</上下文因素>'
        context_match = re.search(context_pattern, text, re.DOTALL)
        if context_match:
            context = context_match.group(1).strip()
            context = re.sub(r'\d+\.\s*|\*\*', '', context)
            context = context.replace('\n', '')
        else:
            return []
        rule_pattern = r'<规则>(.*?)</规则>'
        rule_match = re.search(rule_pattern, text, re.DOTALL)
        if rule_match:
            rules = rule_match.group(1).strip().split('\n')
            rules = [re.sub(r'\d+\.\s*|\*\*', '', rule).strip() for rule in rules]
        else:
            return []
        result = [f"{context} {rule}" for rule in rules]
        return result

    def data_format(self, path,output_txt):
        all_rules = []
        with open(path, "r", encoding="utf-8") as file:
            for line in file:
                data = json.loads(line.strip())
                gpt_result = data.get("gpt_returned_result", "")
                rules = self.process_gpt_returned_result(gpt_result)
                if rules!=[]:
                    all_rules.extend(rules)
        with open(os.path.join(self.config.save_log_dir,output_txt), "w", encoding="utf-8") as r_file:
            r_file.write("\n".join(all_rules))

    def common_prefix(self, str1, str2):
        min_length = min(len(str1), len(str2))
        for i in range(min_length):
            if str1[i] != str2[i]:
                return str1[:i]
        return str1[:min_length]

    def clean_text_based_on_prefix(self,text):
        lines = text.split('\n')
        cleaned_lines = []
        for i in range(len(lines)):
            current_line = lines[i]
            previous_line = lines[i - 1] if i > 0 else ''
            prefix = self.common_prefix(current_line, previous_line)
            remaining = current_line[len(prefix):].strip()
            if remaining == '' or remaining.endswith('：'):
                continue
            cleaned_lines.append(current_line)
        return '\n'.join(cleaned_lines)
    def process_file(self,input_file, output_file):
        with open(input_file, 'r', encoding='utf-8') as file:
            text = file.read()
        cleaned_text = self.clean_text_based_on_prefix(text)
        with open(output_file, 'w', encoding='utf-8') as file:
            file.write(cleaned_text)
def run():
    parser = argparse.ArgumentParser(description="GPT3-For-TEXT-Classification")
    parser.add_argument("--seed", default=2333, type=int, help="random seed")
    parser.add_argument("--random", action="store_true", default=False)
    parser.add_argument("--config_path", default="../config/", type=str, help="path to the config file.")
    parser.add_argument("--test_file_name", default="test", type=str)
    parser.add_argument("--step_idx", default="0-1-2-3", type=str)
    parser.add_argument("--resume", default=False, action="store_true")
    parser.add_argument("--fix_uid", default=False, action="store_true")
    parser.add_argument("-c", "--config_file", type=str, default='config/config.yaml', help="Path to config file")
    args = parser.parse_args()
    step_idx_lst = [str(idx) for idx in args.step_idx.split("-")]
    config = CfgNode(new_allowed=True)
    config.merge_from_file(args.config_file)
    gpt3_for_text_cls_task = GPT3TextCLS(config=config)
    base_path =  gpt3_for_text_cls_task.config.save_log_dir

    if "0" in step_idx_lst:
        gpt3_for_text_cls_task.data_format(os.path.join( base_path,  "sat/query_update_output"+str(int(gpt3_for_text_cls_task.config.num_combine)+1)+".jsonl"),"sat_rules_pre.txt")
        gpt3_for_text_cls_task.data_format(os.path.join( base_path,  "dsat/query_update_output"+str(int(gpt3_for_text_cls_task.config.num_combine)+1)+".jsonl"),"dsat_rules_pre.txt")

        input_file_path1 = os.path.join(base_path, 'sat_rules_pre.txt')
        output_file_path1 = os.path.join(base_path, 'sat_rules.txt')
        input_file_path2 = os.path.join(base_path, 'dsat_rules_pre.txt')
        output_file_path2 = os.path.join(base_path, 'dsat_rules.txt')

        gpt3_for_text_cls_task.process_file(input_file_path1, output_file_path1)
        gpt3_for_text_cls_task.process_file(input_file_path2, output_file_path2)

    if  "1" in step_idx_lst:
        unjudge_doc_path =os.path.join(base_path, "doc_test_data.jsonl")
        gpt3_for_text_cls_task.doc_to_query_jsonl(unjudge_doc_path)
    if  "2" in step_idx_lst:
        file_path1 = os.path.join(base_path, "sat_rules.txt")
        file_content1 = gpt3_for_text_cls_task.load_text_file(file_path1)
        file_path2 = os.path.join(base_path, "dsat_rules.txt")
        file_content2 = gpt3_for_text_cls_task.load_text_file(file_path2)
        file_content = file_content1 + file_content2
        rules_with_numbers = []
        rule_num_i = 0
        for index, rule in enumerate(file_content, start=1):
            rules_with_numbers.append(f"{index}. {rule}")
            rule_num_i += 1
        rules_string = "\n".join(rules_with_numbers)
        final_string = f"\n{rules_string}"
        step1_save_path = os.path.join( base_path, "query_test_input.jsonl")
        gpt3_for_text_cls_task.run_query_pre_results(step1_save_path, rule_num_i,final_string, True if args.resume else False)
    if "3" in step_idx_lst:
        file_path1 = os.path.join(base_path, "sat_rules.txt")
        file_content1 = gpt3_for_text_cls_task.load_text_file(file_path1)
        file_path2 = os.path.join(base_path, "dsat_rules.txt")
        file_content2 = gpt3_for_text_cls_task.load_text_file(file_path2)
        file_content = file_content1 + file_content2
        gpt_returned_results_with_id_df = gpt3_for_text_cls_task.jsonalresults_to_csv(os.path.join(base_path,"query_test_output.jsonl"),file_content)
        gpt_returned_results_with_id_df.to_csv(os.path.join(base_path, "feature_entry_and_value.csv"),index=False,encoding='utf-8')

if __name__ == "__main__":
    run()