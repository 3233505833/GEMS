
import aiohttp
import asyncio
class Agent(object):
    from typing import Dict, Union, List
    from aiohttp import ClientSession

    async def fetch_status(self, session: ClientSession, url: str, headers: Dict, input_data: Dict) -> Union[Dict, None]:
        try:
            async with session.post(url, json=input_data, headers=headers) as response:
                if response.status == 200:
                    resp = await response.json()
                    response = resp["choices"][0]["message"]["content"]
                    return response
                else:
                    error_resp = await response.json()
                    print(error_resp)
                    return None
        except Exception as e:
            print(f'Error: {e}')
            return None

    async def fetch_with_retry(self, session: ClientSession, url: str, headers: Dict, \
                               input_data: Dict, retry_times: int) -> Union[Dict, None]:
        for _ in range(retry_times):
            result = await self.fetch_status(session, url, headers, input_data)
            if result is None:
                await asyncio.sleep(1)
            else:
                break
        return result

    async def forward(self, model_name, api_keys: list, num_agents, prompt_lst) -> List[str]:
        retry_times = 5
        temperature = 0.7
        top_p = 0.9
        timeout = 300
        url = ""

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_keys[0]}",
        }
        input_data_lst = [{
            "model": model_name,
            "messages": prompt,
            "temperature": temperature,
            "top_p": top_p
        } for prompt in prompt_lst]

        session_timeout = aiohttp.ClientTimeout(total=timeout, connect=60)
        async with aiohttp.ClientSession(timeout=session_timeout) as session:
            requests = [self.fetch_with_retry(session, url, headers, input_data, retry_times) for input_data in
                        input_data_lst]
            response = await asyncio.gather(*requests)
        return response