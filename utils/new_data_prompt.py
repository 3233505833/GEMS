#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from utils.new_data_loader import AbsDataloader
import json
import os
import random
from typing import Dict, List, Union
from utils.new_data_retriever import SimCSERetriever
from utils.new_data_utils import Detokenizer,  encode_md5hash
from utils.new_file_utils import  DataItem
class Prompt(object):
    """
    Desc:
        This is an ABS class for input prompt.
    Slots:
        - model_backbone: (str,) should choose value from ["gpt-3", "roberta"].
        - prompt_strategy: (str,) should choose value from ["0-shot", "1-shot",].
        - instance_num: (int,) should choose value in the range of [0, #-train-instance].
        - instance_strategy: (str,) should choose value from ["random", "topk-sentence-score"].
        - gradient_update: (bool,) should choose value from ["False", "True"].
    """

    __slots__ = ["model_backbone", "prompt_strategy", "instance_num", "instance_strategy", "gradient_update"]

    def __init__(self, key_value_params: Dict = None):
        # instance_num: int = 0, instance_strategy: str = "random_train", gradient_update: bool = False):
        if key_value_params is not None:
            for key in self.__slots__:
                if key in key_value_params.keys():
                    self.__setattr__(key, key_value_params[key])
                    key_value_params.pop(key)
                else:
                    self.__setattr__(key, None)
            if len(key_value_params) != 0:
                raise ValueError(key_value_params)



    def map_predicted_verbalizer_to_label(self):
        raise NotImplementedError

    def _get_config(self):
        config_pairs = {}
        for slot_key in self.__slots__:
            if slot_key in ["tokenizer", "data_retriever", "detokenizer"]:
                slot_value = None
            elif slot_key in ["dataloader"]:
                slot_value = str(self.__getattribute__(slot_key))
            else:
                try:
                    slot_value = self.__getattribute__(slot_key)
                except:
                    slot_value = None
            config_pairs[slot_key] = slot_value
        return config_pairs

    def __str__(self):
        """return the string."""
        config_data = self._get_config()
        return json.dumps(config_data, indent=2, sort_keys=True, ensure_ascii=False)

    @classmethod
    def from_json_file(cls, config_path: str):
        """load config from json assets."""
        with open(config_path, "r", encoding="utf-8") as f:
            config_items = json.load(f)
        filtered_configs = {key: value for key, value in config_items.items() if key in cls.__slots__}
        return cls(filtered_configs)

    def save_to_json(self, save_path: str):
        """save config to file."""
        config_pairs = self._get_config()
        if os.path.exists(save_path):
            raise FileExistsError(f"{save_path}")
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(config_pairs, f, sort_keys=True, indent=2, ensure_ascii=False)
        print(f"SAVE CONFIG TO {save_path}")


class GPT3FewShotSamplingPrompt(Prompt):
    """
    Desc:
        Few-Shot prompt for gpt-3.
    Slots:
        - task_description: (str,)
        - demonstration_pattern: (str, )
            e.g. Input:<demonstration>\n\nSentiment:<verbalizer>
        - verbalizer: (dict, )
            A function that maps a label to the text (a.k.a. label words)
        - assemble_demonstration_strategy: (str),
            i.e. ["fill_pattern", ]
        - max_prompt_len: (int, 1024)
    """
    __slots__ = Prompt.__slots__ + ["task_description", "delimiter", "demonstration_pattern", "verbalizer",
                                    "feasible_verbalizer",
                                    "assemble_demonstration_strategy", "max_prompt_len", "inverse_verbalizer",
                                    "detokenizer", "verbalizer_position_idx", "demonstration_subtask_description",
                                    "assemble_demonstration_pattern", "data_retriever", "data_retriever_candidate_dir",
                                    "retriever_name_or_path",
                                    "retriever_ckpt_path", "file_saved_retriever_results", "demonstration_ranking",
                                    "non_verbalizer", "dataloader", "max_instance_len", "max_explain_len",
                                    "model_generate_max_len", "demonstration_subtask_description_pos", "prompt_suffix","background"]

    def __init__(self, key_value_params: Dict = None):
        super(GPT3FewShotSamplingPrompt, self).__init__(key_value_params)
        # 加载配置文件
        import yaml
        config_path = './config/config.yaml'
        with open(config_path, 'r') as file:
            config = yaml.safe_load(file)

        if config.get('data_name')=="KDD" or config.get('data_name')=="sigir16":#7,11,8,2,1,10,4
            self.background = {
                '1': {
                    'background': '小明所在的部门刚刚招聘了十个新员工，近期需要进行新员工培训。请查找一个适合新员工培训时采用，大约十人参与的破冰游戏的玩法。',
                    'goal': '请你根据搜索结果，讲出给你印象最深的1个破冰游戏的名称，并用一句话描述这个游戏需要做哪些准备。'
                },
                '4': {
                    'background': '小明准备乘坐飞机去美国留学，他可能需要携带很多行李，所以他想研究一下国际航班对手提行李的重量限制、体积限制，对托运行李的重量限制、体积限制，手提行李中能携带多少液体，那些物品必须手提，那些物品必须托运等信息。',
                    'goal': '请你根据搜索结果，说三点国际航班手提行李的注意事项（重量、禁运物品等）。'
                },
                '7': {
                    'background': '小明的一个朋友想戒烟，所以他想知道戒烟的好处，戒烟的副作用，有哪些有效的戒烟方式等信息。',
                    'goal': '请你根据搜索过程中的收获，提三点戒烟的建议（例如：1. 应该保持规律的生活习惯）。'
                },
                '8': {
                    'background': '小明听说谷歌推出了一款“谷歌眼镜”，他很感兴趣，请查找这种产品的功能、使用方式、售价等信息。',
                    'goal': '请你根据搜索过程中的收获，简单说明谷歌眼镜的主要功能。'
                },
                '10': {
                    'background': '小明想在香港购买一台iphone6，请查找国内和香港的iphone6的售价，如何在香港购买iphone，把iphone带回国内是否需要缴纳关税，港版iphone是否支持国内运营商网络等信息。',
                    'goal': '请你根据搜索过程中的收获，说说港版iphone是否对国内移动网络的支持情况等等。'
                },
                '11': {
                    'background': '冬天到了，小明想去游泳，请查找清华大学游泳馆的所在地、开放时间、学生票价格、办理游泳卡价格等信息。',
                    'goal': '请根据搜索结果，给小明尽可能多地提供一些清华大学游泳馆的基本信息（地址、价格、时间等）。'
                },
                '12': {
                    'background': '小明最近对军事很感兴趣，所以他想知道中国第一艘航母辽宁号的信息。请帮他查找辽宁号的基本信息（如排水量，舰长，舷宽，船员人数，航速，武器装备等），辽宁号的历史，航母能起到的战略作用，相对于其他国家的航母，辽宁号的优势和劣势等信息。',
                    'goal': '请根据搜索结果，给小明尽可能多地提供一些辽宁号的基本信息。'
                },
                '2': {
                    'background': '小明5月有一周的假期，想研究一下能去北京的周边哪些地方旅行。请从花费（包括交通、住宿和娱乐），价值（度假时可以进行那些活动）和方便程度三方面考虑，选择一个合适的旅行目的地。',
                    'goal': '请你根据搜索结果，列出你觉得可能可行的备选目的地，并且挑选出你觉得最好的一个地方，说说为什么。'
                },
                '3': {
                    'background': '小明在清华大学附近，想买一辆死飞自行车，请查找可能的购买渠道，注意事项和价格区间。',
                    'goal': '请你根据搜索结果，告诉小明应该如何购买一辆死飞自行车，大概需要花多少钱？'
                }
            }
        else:
            self.background = {
                # example
                '1': {
                    'background': '你对环保和可持续发展很感兴趣，你想了解一些可持续生活方式的实践和建议。',
                    'goal': '请你根据搜索结果，提供三个可持续生活方式的实践和建议，并解释它们对环境的积极影响。'
                },
                '2': {
                    'background': '你对动物保护有浓厚的兴趣，你想详细列举一些国际上知名的动物保护组织和它们的工作领域，以及做过的重大贡献。',
                    'goal': '请你根据搜索结果，介绍两个国际知名的动物保护组织和它们的主要工作领域，以及事迹。'
                }, '3': {
                    'background': ' 你计划在家庭装修中使用智能家居系统，希望了解一些可行的智能家居方案和其优劣势。 ',
                    'goal': ' 根据搜索结果，列举几种智能家居系统，并选择其中一种推荐给别人，解释选择的理由。'
                }, '4': {
                    'background': ' 你最近对素食主义产生兴趣，希望了解素食主义的益处、营养需求和一周的素食饮食计划。 ',
                    'goal': ' 根据搜索结果，提供三点素食主义的健康益处、素食者需要关注的营养因素以及一周的素食饮食建议。'
                }, '5': {
                    'background': ' 你计划在家中搭建一个小型花园，希望了解适合室内种植的植物种类、养护方法和必备工具。 ',
                    'goal': ' 根据搜索结果，提供三种适合室内种植的植物，介绍它们的特点和养护要点，以及必备的种植工具。'
                }, '6': {
                    'background': ' 你计划购买一台新的笔记本电脑，关心性能、轻便性和电池续航等方面。',
                    'goal': ' 根据搜索结果，细心选择两款性能良好，并且适用于大学生日常使用的笔记本电脑，并说明其特点以及理由。'
                }, '7': {
                    'background': ' 你对中国古代历史感兴趣，想了解一些关于秦朝的资料，包括历史背景、重要人物和影响等方面。 ',
                    'goal': ' 根据搜索结果，提供秦朝历史的基本概述，包括建立背景、秦始皇等人物和秦朝的影响。'
                }, '8': {
                    'background': '你的家人计划进行一次家庭健康检查，但不清楚从哪里开始。请搜索一份家庭健康检查清单，包括基本的体检项目和健康建议。 ',
                    'goal': ' 根据搜索结果，提供一份详细的家庭健康检查清单，包括常规体检项目和相关健康建议。'
                }, '9': {
                    'background': '你是一位对计算机网络非常感兴趣的学生，你想深入了解路由器的工作原理和网络数据的传输过程。',
                    'goal': '请你根据搜索结果，解释路由器的工作原理，包括数据包的转发和路由选择算法，并简要描述路由器在网络中的作用和功能。'
                }, '10': {
                    'background': '你最近发烧到39度，头晕腹泻并且四肢乏力。你想通过搜索引擎了解自己患了什么疾病，如何引起的，以及如何治疗。',
                    'goal': '请你给出你可能患有的疾病的名称，是由什么引起的，以及如何治疗。'
                }
            }

        self.dataloader = AbsDataloader()
        self.instance_num = 3
        self.max_instance_len = 200
        self.assemble_demonstration_strategy = "model_generate"

        self.max_explain_len = 100
        self.instance_strategy = "no-simcse-nearest-neighbor"
        self.demonstration_subtask_description_pos = 0
        self.delimiter="\n\n"
        self.max_prompt_len = 1024
        self.demonstration_subtask_description=""
        self.verbalizer = {}
        self.feasible_verbalizer = {label_id: label_token.lower() for label_id, label_token in
                                        self.verbalizer.items()}
        self.inverse_verbalizer = {}
        for label_symbol, label_word in self.feasible_verbalizer.items():
            # k denote labels, like 1, 2, 3.
            if isinstance(label_word, list):
                for token in label_word:
                    assert not any(element.isupper() for element in token)
                    self.inverse_verbalizer[token] = label_symbol
            elif isinstance(label_word, str):
                assert not any(element.isupper() for element in label_word)
                self.inverse_verbalizer[label_word] = label_symbol
            else:
                raise ValueError(self.inverse_verbalizer)
        self.detokenizer = Detokenizer()
        # print(self.file_saved_retriever_results)

        if self.instance_strategy == "simcse-nearest-neighbor":
            data_retriever_loader = self.dataloader#self.llm_dir

            self.data_retriever = SimCSERetriever(mlm_name_or_path="../data/models/bert-base-chinese", max_len=256,
                                                  saved_nearest_neighbor_file=None)
            self.data_retriever.build_index(data_retriever_loader)


    def select_demonstration_instances(self, demonstrations_candidates: List[DataItem] = None,
                                       test_instance: Union[List[str,], str] = None,
                                       shuffle: bool = True, ) -> List[DataItem]:
        sampled_demonstration_lst = self.data_retriever.search(test_instance, top_k=self.instance_num)
        sampled_demonstration_text_lst = [item[0] for item in sampled_demonstration_lst]
        sampled_demonstration_label_lst = [self.data_retriever.text_md5_to_label[encode_md5hash(text_item)] for
                                   text_item in sampled_demonstration_text_lst]#[1]
        sampled_demonstration_query_str_lst=[self.data_retriever.text_md5_to_query_str[encode_md5hash(text_item)] for
                                   text_item in sampled_demonstration_text_lst]#[2]

        sampled_demonstration_task_id_lst = [self.data_retriever.text_md5_to_task_id[encode_md5hash(text_item)] for
                                       text_item in sampled_demonstration_text_lst]  # [3]

        sampled_demonstration_lst = []
        for text_item, label_item,query_str_item,task_id_item in zip(sampled_demonstration_text_lst, sampled_demonstration_label_lst, sampled_demonstration_query_str_lst,sampled_demonstration_task_id_lst):
            if text_item =="" or len(text_item)<60:
                continue
            sampled_demonstration_lst.append(DataItem(text=text_item, label=label_item,query_str=query_str_item,task_id=task_id_item))
        sampled_demonstration_lst = sampled_demonstration_lst
        return sampled_demonstration_lst

    def assemble_demonstrations_batch(self, sampled_demonstration_lst_batch: List[List[DataItem]] = None,
                                      teacher_model=None,
                                      max_len: int = 2048, ) -> str:
        demonstration_info_batch = []
        demonstration_prompt_batch = []
        sampled_demonstration_obs_batch=[]
        for sampled_demonstration_lst in sampled_demonstration_lst_batch:

            sampled_demonstration_obs = [item.text for item in
                                          sampled_demonstration_lst]
            sampled_demonstration_obs_batch.append(sampled_demonstration_obs)


            self.demonstration_pattern = ""


            demonstration_prompt_subtext = []
            for item, obs in zip(sampled_demonstration_lst,sampled_demonstration_obs):
                replaced_prompt = self.demonstration_pattern.replace("<TEXT>", obs)
                demonstration_prompt_subtext.append(replaced_prompt)

            demonstration_prompt_subtext = [
                item.replace("<VERBALIZER-LABEL>", self.verbalizer[str(sampled_demonstration_lst[idx].label)]) for#
                idx, item in
                enumerate(demonstration_prompt_subtext)]
            demonstration_prompt_subtext = [item.replace("<BACKGROUND>", str(
                self.background[sampled_demonstration_lst[idx].task_id]['background'] +
                self.background[sampled_demonstration_lst[idx].task_id]['goal'])) for idx, item in
                                            enumerate(demonstration_prompt_subtext)]
            demonstration_prompt_subtext = [item.replace("<QUERY>", str(sampled_demonstration_lst[idx].query_str)) for
                                            idx, item in
                                            enumerate(demonstration_prompt_subtext)]
            if self.demonstration_subtask_description_pos == 0:
                demonstration_prompt = [self.demonstration_subtask_description + f"{self.delimiter}" + item for item
                                        in
                                        demonstration_prompt_subtext]
            elif self.demonstration_subtask_description_pos == -1:
                demonstration_prompt = [item + f"{self.delimiter}" + self.demonstration_subtask_description for item
                                        in
                                        demonstration_prompt_subtext]
            else:
                raise ValueError(self.demonstration_subtask_description_pos)

            demonstration_prompt_batch.append(demonstration_prompt)
        transposed_list = list(zip(*demonstration_prompt_batch))
        demonstration_prompt_batch = [list(row) for row in zip(*transposed_list)]
        model_generated_info_batch=[]
        for i in range(len(demonstration_prompt_batch)):
            self.model_generate_max_len = 3000
            model_generated_info = teacher_model.forward(demonstration_prompt_batch[i])

            assert len(model_generated_info) == len(demonstration_prompt_batch[i])

            model_generated_info_batch.append(model_generated_info)
        transposed_generated_list = list(zip(*model_generated_info_batch))
        model_generated_info_batch = [list(row) for row in zip(*transposed_generated_list)]
        for model_generated_info, sampled_demonstration_lst, sampled_demonstration_obs in zip(model_generated_info_batch,
                                                                   sampled_demonstration_lst_batch,sampled_demonstration_obs_batch):
            demonstration_info = ""
            model_generated_info = [item.strip().replace("\n\n", "\n") for item in model_generated_info]#model_generated_info不可迭代
            model_generated_info = [self._clip_text_by_space_len(item, self.max_explain_len) for item in
                                    model_generated_info]
            assert len(model_generated_info) == len(sampled_demonstration_lst)
            # 3. assemble demonstration
            self.assemble_demonstration_pattern = ""
            for demon, model_gen, obs in zip(sampled_demonstration_lst, model_generated_info,sampled_demonstration_obs):
                current_demon_info = self.assemble_demonstration_pattern.replace("<TEXT>",
                                                                                     obs,
                                                                                     )
                current_demon_info = current_demon_info.replace("<BACKGROUND>",
                                                                self.background[demon.task_id]['background'] +
                                                                self.background[demon.task_id]['goal'])
                current_demon_info = current_demon_info.replace("<QUERY>", demon.query_str)
                current_demon_info = current_demon_info.replace("<VERBALIZER-LABEL>",
                                                                self.verbalizer[str(demon.label)])
                current_demon_info = current_demon_info.replace("<MODEL-GENERATE>", model_gen)
                demonstration_info += current_demon_info + self.delimiter
            demonstration_info_batch.append(demonstration_info)

        return demonstration_info_batch#


    def get_model_input_batch(self, instance_text_batch: List[str], data_item: List[DataItem],demonstrations_candidates: List[DataItem] = None,
                              sampled_demonstration_lst: List[DataItem] = None, teacher_model=None,
                              need_detokenize: bool = True, max_len: int = None) -> List[str]:
        user_few=False

        self.task_description = "",
        if user_few==True:

            if sampled_demonstration_lst is None:
                sampled_demonstration_batch_lst = [self.select_demonstration_instances(demonstrations_candidates,
                                                                                       test_instance=instance_text) for
                                                   instance_text in instance_text_batch]

            demonstration_info_batch = self.assemble_demonstrations_batch(sampled_demonstration_batch_lst,
                                                                          teacher_model=teacher_model,
                                                                          max_len=self.max_prompt_len)

            if need_detokenize:
                instance_text_batch = [self.detokenizer.detokenize(instance_text) for instance_text in instance_text_batch]
            instance_text_batch = [self._clip_text_by_space_len(instance_text, self.max_instance_len) for instance_text in
                                   instance_text_batch]

            model_input_instance_batch = [
                f"" for
                instance, demonstration_info
                in zip(instance_text_batch, demonstration_info_batch)]

        else:
            if isinstance(self.task_description, tuple):
                self.task_description = self.task_description[0]
            model_input_instance_batch = [
                f"" for
                instance
                in instance_text_batch]


        max_len = self.max_prompt_len if max_len is None else max_len
        if self.max_prompt_len <= max(
                [len(model_input_instance.split(" ")) for model_input_instance in model_input_instance_batch]):
            print(f"WARNING: PROMPT IS TOO LONG.")
            model_input_instance_batch = [self._clip_text_by_space_len(model_input, max_len) for model_input in
                                          model_input_instance_batch]
        model_input_instance_batch_new=[]
        for demon, current_demon_info in zip(data_item, model_input_instance_batch):
            current_demon_info = current_demon_info.replace("<BACKGROUND>",
                                                            self.background[demon.task_id]['background'] +
                                                            self.background[demon.task_id]['goal'])
            current_demon_info = current_demon_info.replace("<QUERY>", demon.query_str)
            model_input_instance_batch_new.append(current_demon_info)
        return model_input_instance_batch_new

    def _clip_text_by_space_len(self, input_text: str, max_space_len: int = 200) -> str:
        input_token = input_text.split(" ")
        if len(input_token) <= max_space_len:
            return input_text

        input_token_clipped = input_token[:max_space_len]
        input_text_clip = " ".join(input_token_clipped)
        return input_text_clip




