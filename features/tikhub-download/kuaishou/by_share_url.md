Dùng để get thông tin video kuaishou thông qua share_url. ví dụ
Get https://api.tikhub.io/api/v1/kuaishou/app/fetch_one_video_by_url

query params:

{
  "share_text": "https://v.kuaishou.com/cNYP0Z"
}


response
```json
{
    "code": 200,
    "request_id": "6c8473cd-ed2a-414c-a9d7-2cc61d6b2481",
    "message": "Request successful. This request will incur a charge.",
    "message_zh": "请求成功，本次请求将被计费。",
    "support": "Discord: https://discord.gg/aMEAS8Xsvz",
    "time": "2026-10-15 20:07:30",
    "time_stamp": 1792120050,
    "time_zone": "America/Los_Angeles",
    "docs": "https://api.tikhub.io/#/Kuaishou-App-API/fetch_one_video_by_share_text_api_v1_kuaishou_app_fetch_one_video_by_url_get",
    "cache_message": "This response is cached and accessible via the URL below for 24 hours at no extra cost. The cache is for request tracing only — it doesn't affect the API's data freshness and won't be returned through the API again.",
    "cache_message_zh": "本次响应已缓存，可通过下方 URL 直接查看，有效期 24 小时，访问缓存链接无额外费用。缓存仅用于请求溯源，不影响接口数据的时效性，也不会再次通过接口返回。",
    "cache_url": "https://cache.tikhub.io/api/v1/cache/public/6c8473cd-ed2a-414c-a9d7-2cc61d6b2481?sign=24fd8ac936d8b422cfacf5addddeb3f0816d42ffce63395c1502b6ef37f67bfd",
    "router": "/api/v1/kuaishou/app/fetch_one_video_by_url",
    "params": {
        "share_text": "https://v.kuaishou.com/cNYP0Z"
    },
    "data": {
        "result": 1,
        "photos": [
            {
                "longVideo": true,
                "supportType": 0,
                "coronaVipInfo": {
                    "vipPhoto": false,
                    "inspireAdInfo": {
                        "posId": 20578,
                        "pageId": 100011251,
                        "subPageId": 100024209
                    },
                    "enableFilmAd": false,
                    "filmAdInfo": {
                        "posId": 9777,
                        "pageId": 100014436,
                        "subPageId": 100017199
                    }
                },
                "enableCoronaViewLater": true,
                "canShowQuickCommentGuide": true,
                "showSpecialFollowIcon": 2,
                "danmakuInfo": {
                    "hasDanmaku": true,
                    "defaultDanmaku": "发个友善的弹幕吧",
                    "danmakuShowDirection": 2,
                    "photoDanmakuGuide": false,
                    "paster": false
                },
                "inputPromptGuide": "这个视频质量不行",
                "enableFullScreenPlay": false,
                "recreationSetting": 1,
                "showGrDetailPage": false,
                "captionSearchInfo": {
                    "captionSearchType": 2,
                    "sessionId": "MzIwXzBfMTc5MjEyMDA1MDU1MF9fNTEw",
                    "searchWordList": [
                        "哥哥我会魔法"
                    ],
                    "actionUrlList": [
                        "kwai://search?keyword=%E5%93%A5%E5%93%A5%E6%88%91%E4%BC%9A%E9%AD%94%E6%B3%95&sessionId=MzIwXzBfMTc5MjEyMDA1MDU1MF9fNTEw&source=search_entrance_cap_keyword&extParams=%7B%22refer%5Fphoto%5Fid%22%3A%22152529834216%22%2C%22biz%5Fsource%22%3A%22caption%22%7D&alwaysUploadExtParams=true"
                    ],
                    "offsetList": [
                        0
                    ],
                    "queryIdList": [
                        "12884d6cc3162e18e00d3f66e82dc247"
                    ],
                    "extParams": "{\"entrySourceList\":[\"search_entrance_cap_keyword\"]}\n",
                    "dataSource": 0
                },
                "sourcePhotoPage": "sp",
                "commentTopBarPriority": [
                    {
                        "bizType": "PLC",
                        "subBizType": "51"
                    },
                    {
                        "bizType": "SEARCH",
                        "subBizType": "GUESS_SEARCH"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "62"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "44"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "1"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "3"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "64"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "2"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "25"
                    },
                    {
                        "bizType": "FANSTOP",
                        "subBizType": "PROMOTION"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "52"
                    },
                    {
                        "bizType": "PLC",
                        "subBizType": "63"
                    }
                ],
                "musicStrategy": {
                    "isMusicMuted": false
                },
                "user_settings": {
                    "tabConfig": [],
                    "display_photo_like_list": false,
                    "display_photo_collect_list": false
                },
                "commentGuessSearch": {
                    "searchWord": "李秀妍和榜一大哥的视频",
                    "iconUrl": "https://ali2.a.kwimgs.com/udata/pkg/se-cdn/search_blue3x.png",
                    "displayPrefix": "相关搜索：",
                    "searchWordMD5": "c541e248be165bd097c418eb43aa4a47",
                    "sessionId": "MzIwXzBfMTc5MjEyMDA1MDU1MF9fNTEw",
                    "searchWordUrl": "kwai://search?keyword=李秀妍和榜一大哥的视频&sessionId=MzIwXzBfMTc5MjEyMDA1MDU1MF9fNTEw&source=search_entrance_comment_trending&extParams={\"refer_photo_id\":\"152529834216\",\"adQuerySource\":\"\",\"biz_source\":\"cmt_gys\",\"statistic_flag\":\"0\",\"recall_source\":\"p2q_semantic_recall_v1\"}&alwaysUploadExtParams=true",
                    "extParams": "{\"all_source\":\"p2q_semantic_recall_v1\",\"entrySource\":\"search_entrance_comment_trending\",\"rel_score\":\"0.519396\",\"stg_recall_source\":\"p2q_semantic_recall_v1\"}\n"
                },
                "videoColdStartType": 0,
                "savePlayProgressStrategy": 2,
                "musicDisk": {
                    "expand": false
                },
                "enableCoronaDetailPage": false,
                "feedSwitches": {
                    "disableCommentLikeAnimation": false,
                    "disable61ActivityAnimation": true,
                    "enablePlayerPanel": true,
                    "enablePictureCommentForPhoto": true
                },
                "editInfo": {},
                "photoReward": {
                    "canFreeFavorAuthor": false,
                    "favorGuideStrategy": 0,
                    "descNotClickText": "152 赞赏",
                    "rewardCount": 152
                },
                "captionToComment": "哥哥我会魔法一人就能变成两@李秀妍u(O4489551526) #李秀妍u #为自己代言",
                "subscribeNotification": false,
                "sharePassingParam": "{\"trendingType\":\"UNKNOWN\",\"mainTitle\":\"\",\"subTitle\":\"\",\"likeCount\":91752,\"commentCount\":0,\"shareCount\":0,\"collectCount\":0,\"authorId\":3795214411}",
                "ptp": "",
                "collect_count": 9964,
                "hasVote": false,
                "commentInfo": {
                    "permissions": 191,
                    "commentCountSpecialEffect": true,
                    "commentEducationGuide": {
                        "guideType": 0,
                        "triggerCharCount": 0
                    },
                    "enableAIPresetGuide": false,
                    "commentIconType": 0
                },
                "disableCommentDislike": false,
                "type": 1,
                "duration": 30266,
                "plcFeatureEntryAbFlag": 3,
                "noNeedToRequestPLCApi": true,
                "plcResponseTime": 1792120050542,
                "plcHighPriorityThanBottomEntry": false,
                "liked": 0,
                "streamManifest": {
                    "version": "2.0.0",
                    "businessType": 2,
                    "mediaType": 2,
                    "videoId": "aae0a1df7ea3b7f0",
                    "hideAuto": false,
                    "manualDefaultSelect": false,
                    "stereoType": 0,
                    "adaptationSet": [
                        {
                            "id": 1,
                            "duration": 30299,
                            "representation": [
                                {
                                    "id": 1,
                                    "url": "http://v1.kwaicdn.com/ksc2/q0s79kpsZKrhmkInQ3D3ps6Eu-IUSQvBiYf4Z_zzlIDkP-_3F_xg2z9_uhkrnt1wT0DnsZ31-Zs22PVe5C2xecRmoX8M5LWqS0uDiR6n40AdPKVEsMSXTP7gKuEPlUa8.mp4?pkey=AAWGfCyOI6rM-ApI2F2QDHeU0CDnTazKw81qT1JnA-IecZ99LoVgZqKfnyqTc8AxtTh6g86mz75A0pgIyhnsAfB03cEp3d9a84tsmuXg7igT7F0EeG9ilAibOdWni_OQL9g&tag=1-1792120050-sp-0-8htod8jl7j-4eaa03ec41a00aa4&clientCacheKey=3xgqdzu8cnrpmqq_cd330b62&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7UltraV2&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/nGXT7o_Gz-W3uqV0luXz_WavsjnR4ONmUm5e3HQ4yBCBbAbxQY8144yrw-W4ddwOeabOUwtq0SEuALqcyymeG1NeEhwgDLJgpShzLYZNPvl8-48zupaZLHSmFjJav7Ht.mp4?pkey=AAUz6GqMsDLvQj_8pTbJwKTQRuboo3FCOwlFIFvXvHvncAUXYh98-jQgar0bdmIRp-NPEGOHZwDNFZqzaIjXq6nOHhdpAtr5rE_6Nflj3fmV5sAJOJWW7Knbx2PS2VVRiw0&tag=1-1792120050-sp-1-8mdazhtbpi-59a19b6460b24fca&clientCacheKey=3xgqdzu8cnrpmqq_cd330b62&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7UltraV2&ss=vpm"
                                    ],
                                    "maxBitrate": 5700,
                                    "avgBitrate": 854,
                                    "videoCodec": "venus7-cape4-v1",
                                    "width": 1080,
                                    "height": 1442,
                                    "frameRate": 30.00033,
                                    "quality": 2.05,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": -1.0,
                                        "FRPost": -1.0,
                                        "NRPost": -1.0,
                                        "kvqVersion": "v7",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.06019999831914902,
                                        "blur": 0.6904000043869019
                                    },
                                    "qualityType": "1080p",
                                    "qualityLabel": "1080p",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=aae0a1df7ea3b7f0/ttExplain=HEVC_VenusV7_1080P_高码率_质臻轻流/tt=v7UltraV2",
                                    "hdrType": 0,
                                    "fileSize": 3237908,
                                    "bitratePattern": [
                                        999,
                                        827,
                                        1141,
                                        192,
                                        191
                                    ],
                                    "adaptiveType": 7,
                                    "minorInfo": "-b1f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -13.599,
                                    "makeupGain": 1.513,
                                    "realLoudness": -10.073,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "colorInfo": {}
                                },
                                {
                                    "id": 2,
                                    "url": "http://v1.kwaicdn.com/ksc2/q0s79kpsZKrhmkInQ3D3ps6Eu-IUSQvBiYf4Z_zzlIDkP-_3F_xg2z9_uhkrnt1wT0DnsZ31-Zs22PVe5C2xecRmoX8M5LWqS0uDiR6n40AdPKVEsMSXTP7gKuEPlUa8.mp4?pkey=AAXiVJ8pTUDvxGT8lUl0OyTth7wtOdmYU57tZq12qYIwTag0NR21sfQBB7zHF7Nxj9sWti4VjmHA8VspOuaHA2HKWxOdUTP1I3tbmgRCWPRvSMGvtnSC0qbPIWfJT990t90&tag=1-1792120050-sp-0-j5hcfumcg8-b9eeeb607b3b2b32&clientCacheKey=3xgqdzu8cnrpmqq_cd330b62&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7UltraV2&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/nGXT7o_Gz-W3uqV0luXz_WavsjnR4ONmUm5e3HQ4yBCBbAbxQY8144yrw-W4ddwOeabOUwtq0SEuALqcyymeG1NeEhwgDLJgpShzLYZNPvl8-48zupaZLHSmFjJav7Ht.mp4?pkey=AAURE4CFU9OpZQOdLHkLA10GnR5LA2f3cYYlhHUR5hgzKT2uJHQT5_fdlM9rbpbLpLltrv-szyUt9tD4MGCbRekSh4VLhFzId8O5CPEIWHUZntJEQHywmcyfZuvBnxoozo4&tag=1-1792120050-sp-1-zxayrcge0m-5f992225e32fee19&clientCacheKey=3xgqdzu8cnrpmqq_cd330b62&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7UltraV2&ss=vpm"
                                    ],
                                    "maxBitrate": 5700,
                                    "avgBitrate": 854,
                                    "videoCodec": "venus7-cape4-v1",
                                    "width": 1080,
                                    "height": 1442,
                                    "frameRate": 30.00033,
                                    "quality": 2.05,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": -1.0,
                                        "FRPost": -1.0,
                                        "NRPost": -1.0,
                                        "kvqVersion": "v7",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.06019999831914902,
                                        "blur": 0.6904000043869019
                                    },
                                    "qualityType": "1080p",
                                    "qualityLabel": "1080p",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=aae0a1df7ea3b7f0/ttExplain=HEVC_VenusV7_1080P_高码率_质臻轻流/tt=v7UltraV2",
                                    "hdrType": 0,
                                    "fileSize": 3237908,
                                    "bitratePattern": [
                                        999,
                                        827,
                                        1141,
                                        192,
                                        191
                                    ],
                                    "adaptiveType": 7,
                                    "minorInfo": "-b2f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -13.599,
                                    "makeupGain": 1.513,
                                    "realLoudness": -10.073,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "colorInfo": {}
                                },
                                {
                                    "id": 3,
                                    "url": "http://v1.kwaicdn.com/ksc2/dI4E33-rvBtK-GXrSyAEYlGAiLesOrdfqc5ysHRmR_laI3EQPNpMxd-AeS8Lfx3rKapQm-zrkACwM-Rg00Ws-ZvWbjZ2KKJ4KzCgf-jyJDtfG_0suZAHZK0CZLScubNT.mp4?pkey=AAWFJ2z8_4dA4fDxyu-DUg07x18GLqQl_V6n7b_-UUbAsa4jhTQOKwGIPbrJL7Y42zLEW7k1C3k2Nn3kLOkC-d8tlqWjocy8UUsiYINQa1w21VSekHDpqDeQdUPgfg9sSSI&tag=1-1792120050-sp-0-p3x3xtazdy-5df04ea7b31e2031&clientCacheKey=3xgqdzu8cnrpmqq_b8d98dd9&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7HighV2&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/q1XIvDP80aiMmKU00Ofi4UHkxgHh9XhF34fsY-6KcKGnrmcCY0tKtx7Uoby-JpttHwT2Z27kIKBibNbDozaP6JeJ2Us4G4wz7o4eVj676vP6UXQcQqMnEzfoEeIygpR7.mp4?pkey=AAXJ0kXqXihC2L9Zmg1LeQJHzxmCjtd1w1Dnz44f2JIUYU1ZHdw9P1E0B7Tnhn4h_bhfYzciLmMarQvucOeJsJ-O5i1OW5dwYhVR-t6uatY09luZTZSef4TI-cG26L9BBpw&tag=1-1792120050-sp-1-1rhlz5bfve-561b0acacac858b7&clientCacheKey=3xgqdzu8cnrpmqq_b8d98dd9&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7HighV2&ss=vpm"
                                    ],
                                    "maxBitrate": 3400,
                                    "avgBitrate": 508,
                                    "videoCodec": "venus7-cape4-v1",
                                    "width": 720,
                                    "height": 960,
                                    "frameRate": 30.00033,
                                    "quality": 1.92,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": -1.0,
                                        "FRPost": -1.0,
                                        "NRPost": -1.0,
                                        "kvqVersion": "v7",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.14010000228881836,
                                        "blur": 0.6969000101089478
                                    },
                                    "qualityType": "720p",
                                    "qualityLabel": "高清",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=aae0a1df7ea3b7f0/ttExplain=HEVC_VenusV7_720P_高码率_质臻轻流/tt=v7HighV2",
                                    "hdrType": 0,
                                    "fileSize": 1927756,
                                    "bitratePattern": [
                                        525,
                                        468,
                                        687,
                                        132,
                                        102
                                    ],
                                    "adaptiveType": 0,
                                    "minorInfo": "-b1f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -13.599,
                                    "makeupGain": 1.513,
                                    "realLoudness": -10.073,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "colorInfo": {}
                                },
                                {
                                    "id": 4,
                                    "url": "http://v1.kwaicdn.com/ksc2/dI4E33-rvBtK-GXrSyAEYlGAiLesOrdfqc5ysHRmR_laI3EQPNpMxd-AeS8Lfx3rKapQm-zrkACwM-Rg00Ws-ZvWbjZ2KKJ4KzCgf-jyJDtfG_0suZAHZK0CZLScubNT.mp4?pkey=AAVjaGogpi_ODtOpytNSQyHD58OisNiNZ-sb9n1qglE0ZSI2_aT7vmZDDC6HxE8TJjsQSJfTg0ICtLq2sD-QUX6y0arEfAvOF6A6gxGGzRqdGDuPUPxeSpjULW0vRHau6Io&tag=1-1792120050-sp-0-vc2nsusqpk-bbd8ef002bbc1ef6&clientCacheKey=3xgqdzu8cnrpmqq_b8d98dd9&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7HighV2&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/q1XIvDP80aiMmKU00Ofi4UHkxgHh9XhF34fsY-6KcKGnrmcCY0tKtx7Uoby-JpttHwT2Z27kIKBibNbDozaP6JeJ2Us4G4wz7o4eVj676vP6UXQcQqMnEzfoEeIygpR7.mp4?pkey=AAWvPHARmTCu3vpBdoYs6aaSbaiHfh0VFEQVerLPJu70GQByUxzU8aPdlMyeEUTXwkmpa__w-U5MTqWveTcSNplgeWFnY2N0fAvXajNkGY-jfZh_F6BiJNJioCvCDU3xoNk&tag=1-1792120050-sp-1-wnqljl8ga4-9e5c5c2f86a86b48&clientCacheKey=3xgqdzu8cnrpmqq_b8d98dd9&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7HighV2&ss=vpm"
                                    ],
                                    "maxBitrate": 3400,
                                    "avgBitrate": 508,
                                    "videoCodec": "venus7-cape4-v1",
                                    "width": 720,
                                    "height": 960,
                                    "frameRate": 30.00033,
                                    "quality": 1.92,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": -1.0,
                                        "FRPost": -1.0,
                                        "NRPost": -1.0,
                                        "kvqVersion": "v7",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.14010000228881836,
                                        "blur": 0.6969000101089478
                                    },
                                    "qualityType": "720p",
                                    "qualityLabel": "高清",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=aae0a1df7ea3b7f0/ttExplain=HEVC_VenusV7_720P_高码率_质臻轻流/tt=v7HighV2",
                                    "hdrType": 0,
                                    "fileSize": 1927756,
                                    "bitratePattern": [
                                        525,
                                        468,
                                        687,
                                        132,
                                        102
                                    ],
                                    "adaptiveType": 0,
                                    "minorInfo": "-b2f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -13.599,
                                    "makeupGain": 1.513,
                                    "realLoudness": -10.073,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "colorInfo": {}
                                },
                                {
                                    "id": 5,
                                    "url": "http://v1.kwaicdn.com/ksc2/dI4E33-rvBtK-GXrSyAEYlGAiLesOrdfqc5ysHRmR_laI3EQPNpMxd-AeS8Lfx3rKapQm-zrkACwM-Rg00Ws-ZvWbjZ2KKJ4KzCgf-jyJDtfG_0suZAHZK0CZLScubNT.mp4?pkey=AAXgBVp3TNtUru7V7U99VM_ftIKfrjMKqKzxa33tUFytlJIk2fAptc5DHyN4r0FL8NpaEZpThDqrwtxMi6NHO2xeTnLxTTWFYmAvCpHi4GAX1CvdPAessMuW8GZxB0ut4KQ&tag=1-1792120050-sp-0-wccpm6q6zh-c9f5fa1a675731ad&clientCacheKey=3xgqdzu8cnrpmqq_b8d98dd9&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7HighV2&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/q1XIvDP80aiMmKU00Ofi4UHkxgHh9XhF34fsY-6KcKGnrmcCY0tKtx7Uoby-JpttHwT2Z27kIKBibNbDozaP6JeJ2Us4G4wz7o4eVj676vP6UXQcQqMnEzfoEeIygpR7.mp4?pkey=AAVStn2VWB1rTzqVNieiJBTPLyiFS4euJDeRIOBirJZXcmyzlzwRfHH-ZgUGTmVXJgDE9vGfy4UEa-Wd_qYlUl5GL_TduK3kGzdmImrlr-exzb03zTxjePOAfsycqUM3Wkg&tag=1-1792120050-sp-1-jfkjbrgmbg-75bfb728943c4460&clientCacheKey=3xgqdzu8cnrpmqq_b8d98dd9&di=420af61e&bp=10321&kwai-not-alloc=35&tt=v7HighV2&ss=vpm"
                                    ],
                                    "maxBitrate": 3400,
                                    "avgBitrate": 508,
                                    "videoCodec": "venus7-cape4-v1",
                                    "width": 720,
                                    "height": 960,
                                    "frameRate": 30.00033,
                                    "quality": 1.92,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": -1.0,
                                        "FRPost": -1.0,
                                        "NRPost": -1.0,
                                        "kvqVersion": "v7",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.14010000228881836,
                                        "blur": 0.6969000101089478
                                    },
                                    "qualityType": "576p",
                                    "qualityLabel": "标清",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=aae0a1df7ea3b7f0/ttExplain=HEVC_VenusV7_720P_高码率_质臻轻流/tt=v7HighV2",
                                    "hdrType": 0,
                                    "fileSize": 1927756,
                                    "bitratePattern": [
                                        525,
                                        468,
                                        687,
                                        132,
                                        102
                                    ],
                                    "minorInfo": "-b1f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -13.599,
                                    "makeupGain": 1.513,
                                    "realLoudness": -10.073,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "colorInfo": {}
                                }
                            ]
                        }
                    ],
                    "playInfo": {
                        "bizType": 0,
                        "cdnTimeRangeLevel": 0,
                        "strategyBus": "{\n  \"isFreeNode\" : 0,\n  \"photoScore\" : {\n    \"adNotserialScore\" : 0,\n    \"commonLightnessScore\" : 9,\n    \"gmvClarityScore\" : 1,\n    \"commonLightness2Score\" : 0,\n    \"commonClarity3Score\" : 1,\n    \"commonClarityScore\" : 1,\n    \"gmvClarity2Score\" : 4,\n    \"commonKs1080pScore\" : 0,\n    \"commonLoudScore\" : 0,\n    \"commonPunishScore\" : 0,\n    \"commonBrightScore\" : 0,\n    \"commonStarScore\" : 0,\n    \"commonClarity2Score\" : 0,\n    \"adPostScore\" : 1,\n    \"commonMarkScore\" : 0,\n    \"commonGovScore\" : 0,\n    \"commonNb1080pScore\" : 0,\n    \"commonEqualizerScore\" : 0,\n    \"commonSharpScore\" : 0,\n    \"adRdScore\" : 3000,\n    \"gmvPostScore\" : 1,\n    \"commonRdScore\" : 3000,\n    \"commonLpmScore\" : 9\n  }\n}"
                    },
                    "videoFeature": {
                        "blurProbability": 0.4877685606479645,
                        "blockyProbability": 0.40822291374206543,
                        "avgEntropy": 5.405688607692719,
                        "mosScore": 0.3985188603401184,
                        "contrast": 0.54781187,
                        "underExposed": 0.13861924,
                        "overExposed": 1.937151e-6,
                        "capSrc": 2.7120115e-7
                    },
                    "audioFeature": {
                        "audioQuality": 63.684,
                        "musicProbability": 0.9793,
                        "dialogProbability": 0.0207,
                        "backgroundSoundProbability": 0.0,
                        "stereophonicRichness": 0.0,
                        "audioClip": 0.0,
                        "audioSnr": 60.0,
                        "effectiveBandwidthInHz": 13638.333
                    }
                },
                "main_mv_urls": [
                    {
                        "cdn": "v1.kwaicdn.com",
                        "url": "http://v1.kwaicdn.com/ksc1/o1jePJtTEoYm0doMk599I6r7JIMFBR_C3mHaa57wyP9ZlNLCKq_ZfJH9ZBY0jTVb9zMVNo5YYJCrj02hCTAsQmxfHOIzrinJTgirsG-xDo6fnuIgy8sbHzjFZChj6UoylsUp2lwbpOrIONpHoAcb-q4v6G30WRKh_YD4V-NvRjBwkRdblD4fPrGT3sYCBjkm.mp4?pkey=AAXicxdPIgnvgxiv9xuW-JZrMOtK6Y7QjggZhhCYeWIBwzLQwhDLafwBVsNnBfv64QIvrui8hZkdXUHQMSDpjFdybngS_fnNn6s_dX3fwywJwyjzLvEr3QP2p_nRtWh_h6M&tag=1-1792120050-sp-0-3m9r2njrek-7b008bc4c307e83b&type=hot&clientCacheKey=3xgqdzu8cnrpmqq_b.mp4&tt=b&di=420af61e&bp=10321"
                    },
                    {
                        "cdn": "v22.kwaicdn.com",
                        "url": "http://v22.kwaicdn.com/ksc1/o1jePJtTEoYm0doMk599I6r7JIMFBR_C3mHaa57wyP9ZlNLCKq_ZfJH9ZBY0jTVb9zMVNo5YYJCrj02hCTAsQmxfHOIzrinJTgirsG-xDo6fnuIgy8sbHzjFZChj6UoylsUp2lwbpOrIONpHoAcb-q4v6G30WRKh_YD4V-NvRjBwkRdblD4fPrGT3sYCBjkm.mp4?pkey=AAVUypnUZId6_qQH2VKKNAl00UoeYnjUCl1bmmV4Zyj3mpI4BDTkXrR0c8n5OTQHaGgySUSw5Y1aFR4UVGB8eQT4aGKWJJxSmfnZVmupoBG-kO9bIZmI_Ov4HmNBzoqStV0&tag=1-1792120050-sp-1-4ygsqvnkr8-b99074c046eb7996&type=hot&clientCacheKey=3xgqdzu8cnrpmqq_b.mp4&tt=b&di=420af61e&bp=10321"
                    }
                ],
                "cover_thumbnail_urls": [
                    {
                        "cdn": "ws2.a.kwimgs.com",
                        "url": "http://ws2.a.kwimgs.com/upic/2024/12/29/22/BMjAyNDEyMjkyMjE1NDJfMzc5NTIxNDQxMV8xNTI1Mjk4MzQyMTZfMV8z_hd_B9ab9d1e386eb7d98e6174d41e8eef614.kvif?tag=1-1792120050-sp-0-2scs8gfcas-5d97152b1c4e7d86&type=hot&clientCacheKey=3xgqdzu8cnrpmqq_hd.kvif&di=420af61e&bp=10321"
                    },
                    {
                        "cdn": "tx2.a.kwimgs.com",
                        "url": "http://tx2.a.kwimgs.com/upic/2024/12/29/22/BMjAyNDEyMjkyMjE1NDJfMzc5NTIxNDQxMV8xNTI1Mjk4MzQyMTZfMV8z_hd_B9ab9d1e386eb7d98e6174d41e8eef614.kvif?tag=1-1792120050-sp-1-evisfbavi6-002e185eef144a72&type=hot&clientCacheKey=3xgqdzu8cnrpmqq_hd.kvif&di=420af61e&bp=10321"
                    }
                ],
                "ff_cover_thumbnail_urls": [
                    {
                        "cdn": "ws2.a.kwimgs.com",
                        "url": "http://ws2.a.kwimgs.com/upic/2024/12/29/22/BMjAyNDEyMjkyMjE1NDJfMzc5NTIxNDQxMV8xNTI1Mjk4MzQyMTZfMV8z_ff_Bded6443110728fd23f89e140278c2fcc.kvif?tag=1-1792120050-sp-0-ug4mn5jat1-5360f991bf589d7c&type=hot&clientCacheKey=3xgqdzu8cnrpmqq_ff.kvif&di=420af61e&bp=10321"
                    },
                    {
                        "cdn": "tx2.a.kwimgs.com",
                        "url": "http://tx2.a.kwimgs.com/upic/2024/12/29/22/BMjAyNDEyMjkyMjE1NDJfMzc5NTIxNDQxMV8xNTI1Mjk4MzQyMTZfMV8z_ff_Bded6443110728fd23f89e140278c2fcc.kvif?tag=1-1792120050-sp-1-k4g5bfvwjt-a4175c434cc09b34&type=hot&clientCacheKey=3xgqdzu8cnrpmqq_ff.kvif&di=420af61e&bp=10321"
                    }
                ],
                "us_c": 0,
                "comment_count": 3053,
                "slideCommentEntryDisabled": false,
                "frameStyle": 0,
                "photoTextLocationInfo": {
                    "leftRatio": 0.28993,
                    "topRatio": 0.75542,
                    "widthRatio": 0.41666,
                    "heightRatio": 0.04379
                },
                "verified": false,
                "following": 0,
                "headurls": [
                    {
                        "cdn": "p22.a.yximgs.com",
                        "url": "http://p22.a.yximgs.com/uhead/AB/2024/11/24/18/BMjAyNDExMjQxODI2MzJfMzc5NTIxNDQxMV8xX2hkMjc4XzUyNg==_s.jpg"
                    },
                    {
                        "cdn": "p4.a.yximgs.com",
                        "url": "http://p4.a.yximgs.com/uhead/AB/2024/11/24/18/BMjAyNDExMjQxODI2MzJfMzc5NTIxNDQxMV8xX2hkMjc4XzUyNg==_s.jpg"
                    }
                ],
                "user_sex": "U",
                "user_name": "秀妍日记",
                "us_l": true,
                "location": {},
                "time": "2024-12-29 22:16:23",
                "timestamp": 1735481783130,
                "originalPhotoId": "3xgqdzu8cnrpmqq",
                "caption": "哥哥我会魔法一人就能变成两@李秀妍u(O4489551526) #李秀妍u #为自己代言",
                "like_count": 91752,
                "forward_count": 0,
                "view_count": 1576147,
                "share_count": 5781,
                "photo_id": 5193494945927590140,
                "photo_status": 0,
                "shareGuide": {
                    "photoShareGuide": false,
                    "playTimes": 2,
                    "textDisplayDurationInSeconds": 4,
                    "minPlayDurationInSeconds": 15
                },
                "us_d": 0,
                "share_info": "userId=3xsmy336jkzj6ii&photoId=3xgqdzu8cnrpmqq",
                "forward_stats_params": {
                    "et": "1_i/0_sp0"
                },
                "enableShareToStory": true,
                "recoTags": [],
                "soundTrack": {
                    "name": "秀妍日记的作品原声",
                    "duration": 30,
                    "user": {
                        "following": false,
                        "user_id": 3795214411,
                        "profilePagePrefetchInfo": {
                            "profilePageType": 1
                        },
                        "headurl": "http://p22.a.yximgs.com/uhead/AB/2024/11/24/18/BMjAyNDExMjQxODI2MzJfMzc5NTIxNDQxMV8xX2hkMjc4XzUyNg==_s.jpg",
                        "user_sex": "U",
                        "user_name": "秀妍日记",
                        "visitorBeFollowed": false,
                        "eid": "3xsmy336jkzj6ii",
                        "headurls": [
                            {
                                "cdn": "p22.a.yximgs.com",
                                "url": "http://p22.a.yximgs.com/uhead/AB/2024/11/24/18/BMjAyNDExMjQxODI2MzJfMzc5NTIxNDQxMV8xX2hkMjc4XzUyNg==_s.jpg"
                            },
                            {
                                "cdn": "p4.a.yximgs.com",
                                "url": "http://p4.a.yximgs.com/uhead/AB/2024/11/24/18/BMjAyNDExMjQxODI2MzJfMzc5NTIxNDQxMV8xX2hkMjc4XzUyNg==_s.jpg"
                            }
                        ]
                    },
                    "photoId": 5193494945927590140,
                    "imageUrls": [
                        {
                            "cdn": "tx2.a.yximgs.com",
                            "url": "http://tx2.a.yximgs.com/bs2/ost/MTUyNTI5ODM0MjE2XzM3OTUyMTQ0MTE.jpg"
                        },
                        {
                            "cdn": "hw.a.yximgs.com",
                            "url": "http://hw.a.yximgs.com/bs2/ost/MTUyNTI5ODM0MjE2XzM3OTUyMTQ0MTE.jpg"
                        }
                    ],
                    "avatarUrls": [
                        {
                            "cdn": "tx2.a.yximgs.com",
                            "url": "http://tx2.a.yximgs.com/bs2/ost/MTUyNTI5ODM0MjE2XzM3OTUyMTQ0MTE.jpg"
                        },
                        {
                            "cdn": "hw.a.yximgs.com",
                            "url": "http://hw.a.yximgs.com/bs2/ost/MTUyNTI5ODM0MjE2XzM3OTUyMTQ0MTE.jpg"
                        }
                    ],
                    "audioUrls": [
                        {
                            "cdn": "tx2.a.yximgs.com",
                            "url": "http://tx2.a.yximgs.com/bs2/ost/MTUyNTI5ODM0MjE2XzM3OTUyMTQ0MTE.m4a"
                        },
                        {
                            "cdn": "hw.a.yximgs.com",
                            "url": "http://hw.a.yximgs.com/bs2/ost/MTUyNTI5ODM0MjE2XzM3OTUyMTQ0MTE.m4a"
                        }
                    ],
                    "artist": "秀妍日记",
                    "id": "5xt3gqan2yv8t82",
                    "type": 9,
                    "loudness": -15.0,
                    "finalStatus": 0,
                    "genreId": 0,
                    "audioType": 1,
                    "isOffline": false,
                    "hasCopyright": true,
                    "disableEnhancedEntry": true
                },
                "tags": [],
                "tag_hash_type": 1,
                "sameFrame": {
                    "allow": true,
                    "availableDepth": 7
                },
                "adminTags": [],
                "user_id": 3795214411,
                "ext_params": {
                    "mtype": 3,
                    "color": "1B140F",
                    "w": 720,
                    "sound": 30210,
                    "h": 960,
                    "interval": 60,
                    "video": 30266
                },
                "exp_tag": "1_i/0_sp0",
                "serverExpTag": "feed_photo|5193494945927590140|3795214411|1_i/0_sp0",
                "profilePagePrefetchInfo": {
                    "profilePageType": 1
                },
                "followShoot": {
                    "isLipsSyncPhoto": false
                },
                "feedLogCtx": {
                    "stidContainer": "CkMxfDIwMTAyMDc0MDQwODk0MjQ0NjV8cGhvdG86NTE5MzQ5NDk0NTkyNzU5MDE0MHx7InBnIjoic3AifXx7InIiOjB9",
                    "stExParams": "",
                    "logParams": "{}"
                }
            }
        ],
        "host-name": "public-bjzey-c87-kce-node49.idchb1az3.hb1.kwaidc.com"
    }
}
```