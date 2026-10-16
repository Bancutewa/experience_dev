dùng để lấy thông tin qua link copy từ web ví dụ 
url="https://www.kuaishou.com/short-video/3x5fbf3mhfgrn2a?authorId=3xuqqmmbxq6x3fw&streamSource=find&area=homexxbrilliant"

thì nó sẽ gọi endpoint 
https://api.tikhub.io/api/v1/kuaishou/app/fetch_one_video
query params:
{
  "photo_id": "3x5fbf3mhfgrn2a"
}

và response sẽ trả về như
```json

{
 {
    "code": 200,
    "request_id": "58e6ecb2-8d56-41c6-8f37-dcf4b121651e",
    "message": "Request successful. This request will incur a charge.",
    "message_zh": "请求成功，本次请求将被计费。",
    "support": "Discord: https://discord.gg/aMEAS8Xsvz",
    "time": "2026-10-15 20:08:43",
    "time_stamp": 1792120123,
    "time_zone": "America/Los_Angeles",
    "docs": "https://api.tikhub.io/#/Kuaishou-App-API/fetch_one_video_v1_api_v1_kuaishou_app_fetch_one_video_get",
    "cache_message": "This response is cached and accessible via the URL below for 24 hours at no extra cost. The cache is for request tracing only — it doesn't affect the API's data freshness and won't be returned through the API again.",
    "cache_message_zh": "本次响应已缓存，可通过下方 URL 直接查看，有效期 24 小时，访问缓存链接无额外费用。缓存仅用于请求溯源，不影响接口数据的时效性，也不会再次通过接口返回。",
    "cache_url": "https://cache.tikhub.io/api/v1/cache/public/58e6ecb2-8d56-41c6-8f37-dcf4b121651e?sign=104994920b06b70974c893d9953f1d564a4ca82a06eaf2522433918646d9e2cb",
    "router": "/api/v1/kuaishou/app/fetch_one_video",
    "params": {
        "photo_id": "3x5fbf3mhfgrn2a"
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
                    "defaultDanmaku": "有趣的人都在发弹幕",
                    "danmakuShowDirection": 2,
                    "hasDanmaku": true,
                    "paster": false,
                    "photoDanmakuGuide": false
                },
                "inputPromptGuide": "推荐更多类似的内容",
                "enableFullScreenPlay": false,
                "recreationSetting": 1,
                "showGrDetailPage": false,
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
                "disclaimerMsgV2": {
                    "content": "作者声明：个人观点，仅供参考",
                    "type": 1,
                    "riskStyleType": 0
                },
                "musicStrategy": {
                    "isMusicMuted": false
                },
                "user_settings": {
                    "tabConfig": [],
                    "display_photo_like_list": false,
                    "display_photo_collect_list": false
                },
                "commentGuessSearch": {
                    "searchWord": "叙利亚最危险的国家",
                    "iconUrl": "https://ali2.a.kwimgs.com/udata/pkg/se-cdn/search_blue3x.png",
                    "displayPrefix": "相关搜索：",
                    "searchWordMD5": "1f3faaf8908aab5a8ec4b6fd5a33aeec",
                    "sessionId": "MzIwXzBfMTc5MjEyMDEyMjc2MV9fODE5OQ",
                    "searchWordUrl": "kwai://search?keyword=叙利亚最危险的国家&sessionId=MzIwXzBfMTc5MjEyMDEyMjc2MV9fODE5OQ&source=search_entrance_comment_trending&extParams={\"refer_photo_id\":\"203417288175\",\"adQuerySource\":\"\",\"biz_source\":\"cmt_gys\",\"statistic_flag\":\"0\",\"recall_source\":\"p2q_semantic_recall_v8\"}&alwaysUploadExtParams=true",
                    "extParams": "{\"all_source\":\"p2q_semantic_recall_v8\",\"entrySource\":\"search_entrance_comment_trending\",\"rel_score\":\"0.873666\",\"stg_recall_source\":\"p2q_semantic_recall_v8\"}\n"
                },
                "videoColdStartType": 0,
                "savePlayProgressStrategy": 1,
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
                    "descNotClickText": "4 赞赏",
                    "rewardCount": 4
                },
                "captionToComment": "#知识播种计划 #老铁知识百科 最危险的十个国家",
                "subscribeNotification": false,
                "sharePassingParam": "{\"trendingType\":\"UNKNOWN\",\"mainTitle\":\"\",\"subTitle\":\"\",\"likeCount\":4521,\"commentCount\":0,\"shareCount\":0,\"collectCount\":0,\"authorId\":1267016209}",
                "showProgressEnterDetail": true,
                "ptp": "",
                "collect_count": 862,
                "hasVote": false,
                "commentInfo": {
                    "permissions": 191,
                    "commentCountSpecialEffect": true,
                    "commentEducationGuide": {
                        "guideType": 0,
                        "triggerCharCount": 0
                    },
                    "commentIconType": 0,
                    "enableAIPresetGuide": false
                },
                "disableCommentDislike": false,
                "type": 1,
                "duration": 208433,
                "plcFeatureEntryAbFlag": 3,
                "noNeedToRequestPLCApi": true,
                "plcResponseTime": 1792120122757,
                "plcHighPriorityThanBottomEntry": false,
                "liked": 0,
                "streamManifest": {
                    "version": "2.0.0",
                    "businessType": 2,
                    "mediaType": 2,
                    "videoId": "e2211fadfb1fb7aa",
                    "hideAuto": false,
                    "manualDefaultSelect": false,
                    "stereoType": 0,
                    "adaptationSet": [
                        {
                            "id": 1,
                            "duration": 208433,
                            "representation": [
                                {
                                    "id": 1,
                                    "url": "http://v1.kwaicdn.com/ksc2/3T_KzSHVA_6lehp6BONrAqQOtdfTTogDRpvl7IJf3gyG3ru6cLFTZIufV-v16FnEYbi8sL6tMuDyN5GGdNnkg7Bm24tYnN-Ubdb8lpSkvGuZsPQaYPB-xBZYQIemBdT6.mp4?pkey=AAUWOYLsYJFD-I_1h-aGSa7Ac13DvAzGH8MpTu8gqzte-wtReDGcuK4TbBd7zlF7B1VQPbvnhEhLDdmHznXYepfqSRmUHs-f6v-UqiiF3ogOAMwXH3Di4kJ_4LjukWnMf7s&tag=1-1792120122-sp-0-pfu2rpm1wk-535a623dcbbc0456&clientCacheKey=3x5fbf3mhfgrn2a_ec2e16bb&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3UtV6&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/PW0aY7PAeS8BEbJLNnvwJ1JorwkLEkXl0aP0OJ_Zv2OLCTEO22xa_NlxbbCqT8rhUkk0IC3E9sGZ7XNl-hMK6Cq0DOGZcF3otu-aQQxUvRWdzCuxGSYp_Y5Uc-qPYCEb.mp4?pkey=AAV6Ot_qQEM17W2_rXMugMOzZHqEuZUvpmFTeh4EdP26dyYU3-uwjhRbmpFxt-QTq5S86ImvtfmvxMP2s83MT8MF5w4ntD8TOeZMllA93N-UX8zToc_sSQMM5i8TWowJJEU&tag=1-1792120122-sp-1-c3i8ulikjf-c7585fc92376128e&clientCacheKey=3x5fbf3mhfgrn2a_ec2e16bb&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3UtV6&ss=vpm"
                                    ],
                                    "maxBitrate": 5700,
                                    "avgBitrate": 426,
                                    "videoCodec": "v8-cape5-brt-v1",
                                    "width": 1080,
                                    "height": 1920,
                                    "frameRate": 30.0,
                                    "quality": 2.05,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": 3.65,
                                        "FRPost": -1.0,
                                        "NRPost": 3.6407,
                                        "kvqVersion": "v7",
                                        "srModelVersion": "4.0_1080p_0",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.24560000002384186,
                                        "blur": 0.08169999718666077
                                    },
                                    "qualityType": "1080p",
                                    "qualityLabel": "1080p",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=e2211fadfb1fb7aa/ttExplain=HEVC_VenusV8_1080P_高码率_2026-6 亮度V2档位/tt=v8L3UtV6",
                                    "hdrType": 0,
                                    "fileSize": 11122005,
                                    "bitratePattern": [
                                        978,
                                        417,
                                        982,
                                        185,
                                        178
                                    ],
                                    "adaptiveType": 7,
                                    "minorInfo": "-b1f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -11.442,
                                    "makeupGain": 1.181,
                                    "realLoudness": -10.949,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "volumeInfo": {
                                        "loudness": -11.2,
                                        "th": -21.7,
                                        "lra": 2.3,
                                        "lraTh": -31.7,
                                        "lraLow": -12.9,
                                        "lraHigh": -10.6,
                                        "tp": 0.7,
                                        "chCorr": 1.0
                                    },
                                    "colorInfo": {
                                        "yMean": 176.153,
                                        "yMeanMax": 177.4241,
                                        "yMeanMin": 174.2254,
                                        "bright": 2.8079,
                                        "contrast": 3.4434,
                                        "saturation": 2.7151
                                    }
                                },
                                {
                                    "id": 2,
                                    "url": "http://v1.kwaicdn.com/ksc2/3T_KzSHVA_6lehp6BONrAqQOtdfTTogDRpvl7IJf3gyG3ru6cLFTZIufV-v16FnEYbi8sL6tMuDyN5GGdNnkg7Bm24tYnN-Ubdb8lpSkvGuZsPQaYPB-xBZYQIemBdT6.mp4?pkey=AAUy-Rp67G34ZVyRax8xUuf1A9vWxCBA8E8lWs8JhgOxdVNLDQfhNzZke-5MA8sfDeATZGDjjyd5a4AiHXzLvTcD2RQT71HS0cHDEsi-Cr2PSUagVSbswtGxHTG5jBEvI0s&tag=1-1792120122-sp-0-rb3rnpmjoa-0d93d91e8c7c2769&clientCacheKey=3x5fbf3mhfgrn2a_ec2e16bb&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3UtV6&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/PW0aY7PAeS8BEbJLNnvwJ1JorwkLEkXl0aP0OJ_Zv2OLCTEO22xa_NlxbbCqT8rhUkk0IC3E9sGZ7XNl-hMK6Cq0DOGZcF3otu-aQQxUvRWdzCuxGSYp_Y5Uc-qPYCEb.mp4?pkey=AAU9W6iTOigWx1trvV9dqRh3ESJ9IcqOVDb755vwOxewuWQzx5GjVaIUeITkmJ0KIBwxA8G1CBuVke7f2av7Jjld_Il0Ar_wAMjpcReW_2Hk2vu4P8mwzTluORnX9ngST5o&tag=1-1792120122-sp-1-iwfiggyftp-5ec108bf5d2caf7b&clientCacheKey=3x5fbf3mhfgrn2a_ec2e16bb&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3UtV6&ss=vpm"
                                    ],
                                    "maxBitrate": 5700,
                                    "avgBitrate": 426,
                                    "videoCodec": "v8-cape5-brt-v1",
                                    "width": 1080,
                                    "height": 1920,
                                    "frameRate": 30.0,
                                    "quality": 2.05,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": 3.65,
                                        "FRPost": -1.0,
                                        "NRPost": 3.6407,
                                        "kvqVersion": "v7",
                                        "srModelVersion": "4.0_1080p_0",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.24560000002384186,
                                        "blur": 0.08169999718666077
                                    },
                                    "qualityType": "1080p",
                                    "qualityLabel": "1080p",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=e2211fadfb1fb7aa/ttExplain=HEVC_VenusV8_1080P_高码率_2026-6 亮度V2档位/tt=v8L3UtV6",
                                    "hdrType": 0,
                                    "fileSize": 11122005,
                                    "bitratePattern": [
                                        978,
                                        417,
                                        982,
                                        185,
                                        178
                                    ],
                                    "adaptiveType": 7,
                                    "minorInfo": "-b2f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -11.442,
                                    "makeupGain": 1.181,
                                    "realLoudness": -10.949,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "volumeInfo": {
                                        "loudness": -11.2,
                                        "th": -21.7,
                                        "lra": 2.3,
                                        "lraTh": -31.7,
                                        "lraLow": -12.9,
                                        "lraHigh": -10.6,
                                        "tp": 0.7,
                                        "chCorr": 1.0
                                    },
                                    "colorInfo": {
                                        "yMean": 176.153,
                                        "yMeanMax": 177.4241,
                                        "yMeanMin": 174.2254,
                                        "bright": 2.8079,
                                        "contrast": 3.4434,
                                        "saturation": 2.7151
                                    }
                                },
                                {
                                    "id": 3,
                                    "url": "http://v1.kwaicdn.com/ksc2/3T_KzSHVA_6lehp6BONrAqQOtdfTTogDRpvl7IJf3gyG3ru6cLFTZIufV-v16FnEYbi8sL6tMuDyN5GGdNnkg7Bm24tYnN-Ubdb8lpSkvGuZsPQaYPB-xBZYQIemBdT6.mp4?pkey=AAU1RsRj8v2gUgOAZOloUN9xkWQJJuLb-uPQ5CcbX28ohcku7UJph1lQcewy6h5yGHrRKSe5gMenHUp5g18owNrHMhb8lEB3Dl442-auCOd25U3GJMjvK17lEP0RYA-YAKQ&tag=1-1792120122-sp-0-wplri6zyro-45f6b8a95d4bfaf0&clientCacheKey=3x5fbf3mhfgrn2a_ec2e16bb&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3UtV6&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/PW0aY7PAeS8BEbJLNnvwJ1JorwkLEkXl0aP0OJ_Zv2OLCTEO22xa_NlxbbCqT8rhUkk0IC3E9sGZ7XNl-hMK6Cq0DOGZcF3otu-aQQxUvRWdzCuxGSYp_Y5Uc-qPYCEb.mp4?pkey=AAVq1unTeLXfbV1DalI8gMbUp3BDChqKUyj6pB-z0bcd8AYgri5JwB5CONxSN_uUORbznHs5YYPs7BFewc9icJXcMcTd_VyRVvwuuukBFznu0gliKPFHkOm_LlA5Nz8SE14&tag=1-1792120122-sp-1-z8mufe87j1-d68f78c5e6df132f&clientCacheKey=3x5fbf3mhfgrn2a_ec2e16bb&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3UtV6&ss=vpm"
                                    ],
                                    "maxBitrate": 5700,
                                    "avgBitrate": 426,
                                    "videoCodec": "v8-cape5-brt-v1",
                                    "width": 1080,
                                    "height": 1920,
                                    "frameRate": 30.0,
                                    "quality": 2.05,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": 3.65,
                                        "FRPost": -1.0,
                                        "NRPost": 3.6407,
                                        "kvqVersion": "v7",
                                        "srModelVersion": "4.0_1080p_0",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.24560000002384186,
                                        "blur": 0.08169999718666077
                                    },
                                    "qualityType": "1080p",
                                    "qualityLabel": "1080p",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=e2211fadfb1fb7aa/ttExplain=HEVC_VenusV8_1080P_高码率_2026-6 亮度V2档位/tt=v8L3UtV6",
                                    "hdrType": 0,
                                    "fileSize": 11122005,
                                    "bitratePattern": [
                                        978,
                                        417,
                                        982,
                                        185,
                                        178
                                    ],
                                    "adaptiveType": 7,
                                    "minorInfo": "-b3f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -11.442,
                                    "makeupGain": 1.181,
                                    "realLoudness": -10.949,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "volumeInfo": {
                                        "loudness": -11.2,
                                        "th": -21.7,
                                        "lra": 2.3,
                                        "lraTh": -31.7,
                                        "lraLow": -12.9,
                                        "lraHigh": -10.6,
                                        "tp": 0.7,
                                        "chCorr": 1.0
                                    },
                                    "colorInfo": {
                                        "yMean": 176.153,
                                        "yMeanMax": 177.4241,
                                        "yMeanMin": 174.2254,
                                        "bright": 2.8079,
                                        "contrast": 3.4434,
                                        "saturation": 2.7151
                                    }
                                },
                                {
                                    "id": 4,
                                    "url": "http://v1.kwaicdn.com/ksc2/3T_KzSHVA_6lehp6BONrAqQOtdfTTogDRpvl7IJf3gyG3ru6cLFTZIufV-v16FnEYbi8sL6tMuDyN5GGdNnkg7Bm24tYnN-Ubdb8lpSkvGuZsPQaYPB-xBZYQIemBdT6.mp4?pkey=AAXqI2tUSd2IZPXwHKxGmG4LlLtYTl708FNrVOz79pUvI5lH2_jWo8yqcgZ2bX9V5l5jElBdZKePPlGO7zWzho4T2JcmFH0g21rWA28lcUl7xAhhwZZIAVuqPo1nuiLeRzI&tag=1-1792120122-sp-0-gq3vf35mng-44de968ea3802718&clientCacheKey=3x5fbf3mhfgrn2a_ec2e16bb&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3UtV6&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/PW0aY7PAeS8BEbJLNnvwJ1JorwkLEkXl0aP0OJ_Zv2OLCTEO22xa_NlxbbCqT8rhUkk0IC3E9sGZ7XNl-hMK6Cq0DOGZcF3otu-aQQxUvRWdzCuxGSYp_Y5Uc-qPYCEb.mp4?pkey=AAU5tnrjrahCyJCTtMi9VDPymF96VMQ6Wdea1yw04WEeHo2B7dgjOYVsliEpJ8NZ9s1vgRJY_zeXpd2ENXNccQj3K5Y77dcZt2_dayk9UbtrJKjM-F8TQtr_K9YL6iwxvU0&tag=1-1792120122-sp-1-wa02ogfazy-ed0228b0d187299a&clientCacheKey=3x5fbf3mhfgrn2a_ec2e16bb&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3UtV6&ss=vpm"
                                    ],
                                    "maxBitrate": 5700,
                                    "avgBitrate": 426,
                                    "videoCodec": "v8-cape5-brt-v1",
                                    "width": 1080,
                                    "height": 1920,
                                    "frameRate": 30.0,
                                    "quality": 2.05,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": 3.65,
                                        "FRPost": -1.0,
                                        "NRPost": 3.6407,
                                        "kvqVersion": "v7",
                                        "srModelVersion": "4.0_1080p_0",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.24560000002384186,
                                        "blur": 0.08169999718666077
                                    },
                                    "qualityType": "1080p",
                                    "qualityLabel": "1080p",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=e2211fadfb1fb7aa/ttExplain=HEVC_VenusV8_1080P_高码率_2026-6 亮度V2档位/tt=v8L3UtV6",
                                    "hdrType": 0,
                                    "fileSize": 11122005,
                                    "bitratePattern": [
                                        978,
                                        417,
                                        982,
                                        185,
                                        178
                                    ],
                                    "adaptiveType": 7,
                                    "minorInfo": "-b4f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -11.442,
                                    "makeupGain": 1.181,
                                    "realLoudness": -10.949,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "volumeInfo": {
                                        "loudness": -11.2,
                                        "th": -21.7,
                                        "lra": 2.3,
                                        "lraTh": -31.7,
                                        "lraLow": -12.9,
                                        "lraHigh": -10.6,
                                        "tp": 0.7,
                                        "chCorr": 1.0
                                    },
                                    "colorInfo": {
                                        "yMean": 176.153,
                                        "yMeanMax": 177.4241,
                                        "yMeanMin": 174.2254,
                                        "bright": 2.8079,
                                        "contrast": 3.4434,
                                        "saturation": 2.7151
                                    }
                                },
                                {
                                    "id": 5,
                                    "url": "http://v1.kwaicdn.com/ksc2/F0T_KLHqNPhP_KVf7NMyG1uLB0s8Bm4dMoSXrahR-xa5onZn3JKO4IGXFIMSjr7aAUjvbqJp1RUYHUaGOzkoOnrTWflrYgj3yo3OKW6KWF0nAakt0MuqLc9APsG_OtVE.mp4?pkey=AAUaqau5hlK8CgS4GtaQ4hAiWzF4DMHRWvgqw1Wk8W72M_mS1d--AakxwF4O6sm7ypd7N498-RQE2w8tDTBxl6xORxJY3_41Kex4GhGA2UPo8y6n75Z8nd3ufkO4b95VCtM&tag=1-1792120122-sp-0-hdewrutot9-eaa37aa66eb3127e&clientCacheKey=3x5fbf3mhfgrn2a_ececabc2&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3HiV6&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/QVJkuO5BjFHrbazgaabusYgvS4UQ-RuX_1DW135GCVEtGd3Q4Kqp--bXyOUFXv0oNLNXJG02YCumkw7B1tmJ1zt69G86TTZ6OG3VVVsx34PBRkTDmhKzpBN5a339CZky.mp4?pkey=AAXXN5Aobf9vFykooEkmOyf_BSCKTekZsfzpUpVtCmHQchKC0MCRDENuqeoUZ6c2oY1KFPGCf-UyJsRw-wc12uEO4Shd8XvGMX_Eni-ZBiE6_-hBbiMSYHMTFr5TmO7rPW0&tag=1-1792120122-sp-1-pldyrg46if-85df66482cd62860&clientCacheKey=3x5fbf3mhfgrn2a_ececabc2&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3HiV6&ss=vpm"
                                    ],
                                    "maxBitrate": 3400,
                                    "avgBitrate": 294,
                                    "videoCodec": "v8-cape5-brt-v1",
                                    "width": 720,
                                    "height": 1280,
                                    "frameRate": 30.0,
                                    "quality": 1.92,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": 3.6137,
                                        "FRPost": -1.0,
                                        "NRPost": 3.6107,
                                        "kvqVersion": "v7",
                                        "srModelVersion": "4.0_720p_0",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.3109999895095825,
                                        "blur": 0.0746999979019165
                                    },
                                    "qualityType": "720p",
                                    "qualityLabel": "高清",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=e2211fadfb1fb7aa/ttExplain=HEVC_VenusV8_720P_高码率_2026-6 亮度V2档位/tt=v8L3HiV6",
                                    "hdrType": 0,
                                    "fileSize": 7678169,
                                    "bitratePattern": [
                                        706,
                                        285,
                                        706,
                                        119,
                                        131
                                    ],
                                    "adaptiveType": 0,
                                    "minorInfo": "-b1f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -11.442,
                                    "makeupGain": 1.181,
                                    "realLoudness": -10.949,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "volumeInfo": {
                                        "loudness": -11.2,
                                        "th": -21.7,
                                        "lra": 2.3,
                                        "lraTh": -31.7,
                                        "lraLow": -12.9,
                                        "lraHigh": -10.6,
                                        "tp": 0.7,
                                        "chCorr": 1.0
                                    },
                                    "colorInfo": {
                                        "yMean": 175.8169,
                                        "yMeanMax": 176.9546,
                                        "yMeanMin": 173.9479,
                                        "bright": 2.8424,
                                        "contrast": 3.4262,
                                        "saturation": 2.7366
                                    }
                                },
                                {
                                    "id": 6,
                                    "url": "http://v1.kwaicdn.com/ksc2/5TlkIlaG72hgJl_cdZ7vYEdbqR-sOG-6MFE3oyFuf3PsY-n_agtZpzQ0l1BWdyI6UvMjud0ob89LmZ7ObLCt28PP8uDhk0eA7OWH73BeQLrlTbQfUWRKLCZAUXvwBS0I.mp4?pkey=AAWOeF1AhAG2-qkLKxeP8vjcncFGTzplvYb49KXOIvncLgajkpe22x3Y4kD0cXDTza_sPnmcaz8YfQpqWktuLqdXzUF51RFBSc2kKqBsj0IDDkKwa86HGWdo4fxACq2RiMQ&tag=1-1792120122-sp-0-xgf0s7hsmz-a8898a7bc0be3b75&clientCacheKey=3x5fbf3mhfgrn2a_c07f3d6f&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3HmV6&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/0gJMg8-kef-f6gGmPCuhYOkTZLOnZWsze7YsGXEUED-G_dhDxRNDdmaT8fk6CoPNl07fn-WQnAWqzL-TrG6ALcufxUUdY_156H9v4Tma12sYQgnpd9f139ectrBzYrGh.mp4?pkey=AAVHURtXsU_m2Hn5uJbgxqQ4Ddh3Tge-xm1NI1XPmNs4l1PCS4MbT0COdAusarBASd9Jyuqwc4Czzc1q3xE5qr0nd5LNOLOnGMp2kglgRzsMPbd6zgEaScfYprG6FGF-bX8&tag=1-1792120122-sp-1-7ijeuvhwfh-9efc9985f239c635&clientCacheKey=3x5fbf3mhfgrn2a_c07f3d6f&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3HmV6&ss=vpm"
                                    ],
                                    "maxBitrate": 3500,
                                    "avgBitrate": 273,
                                    "videoCodec": "v8-cape5-brt-v1",
                                    "width": 720,
                                    "height": 1280,
                                    "frameRate": 30.0,
                                    "quality": 1.5,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": 3.5991,
                                        "FRPost": -1.0,
                                        "NRPost": 3.6032,
                                        "kvqVersion": "v7",
                                        "srModelVersion": "4.0_720p_0",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.3077999949455261,
                                        "blur": 0.07670000195503235
                                    },
                                    "qualityType": "720p",
                                    "qualityLabel": "高清",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=e2211fadfb1fb7aa/ttExplain=HEVC_VenusV8_720P_中码率_2026-6 亮度V2档位/tt=v8L3HmV6",
                                    "hdrType": 0,
                                    "fileSize": 7134906,
                                    "bitratePattern": [
                                        661,
                                        261,
                                        661,
                                        111,
                                        124
                                    ],
                                    "adaptiveType": 0,
                                    "minorInfo": "-b2f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -11.442,
                                    "makeupGain": 1.181,
                                    "realLoudness": -10.949,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "volumeInfo": {
                                        "loudness": -11.2,
                                        "th": -21.7,
                                        "lra": 2.3,
                                        "lraTh": -31.7,
                                        "lraLow": -12.9,
                                        "lraHigh": -10.6,
                                        "tp": 0.7,
                                        "chCorr": 1.0
                                    },
                                    "colorInfo": {
                                        "yMean": 175.6782,
                                        "yMeanMax": 176.9518,
                                        "yMeanMin": 173.7279,
                                        "bright": 2.8695,
                                        "contrast": 3.4338,
                                        "saturation": 2.7273
                                    }
                                },
                                {
                                    "id": 7,
                                    "url": "http://v1.kwaicdn.com/ksc2/F0T_KLHqNPhP_KVf7NMyG1uLB0s8Bm4dMoSXrahR-xa5onZn3JKO4IGXFIMSjr7aAUjvbqJp1RUYHUaGOzkoOnrTWflrYgj3yo3OKW6KWF0nAakt0MuqLc9APsG_OtVE.mp4?pkey=AAUBi8srb1Y214Smt-zmpDdDvQ3mJHno9L_-CwKtPePTQd6IH2kJzqhnmyh7J3lY_nuSFtbvc7R2fl-WSkwWrbLhmVDuvyEhZIUkY1nWYFi-_YXBWWxwuRBEyPIjeUFi6qA&tag=1-1792120122-sp-0-qe0onqtcac-d25f7f8d198aa418&clientCacheKey=3x5fbf3mhfgrn2a_ececabc2&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3HiV6&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/QVJkuO5BjFHrbazgaabusYgvS4UQ-RuX_1DW135GCVEtGd3Q4Kqp--bXyOUFXv0oNLNXJG02YCumkw7B1tmJ1zt69G86TTZ6OG3VVVsx34PBRkTDmhKzpBN5a339CZky.mp4?pkey=AAX9Z_Lf5eqjZnQCCUxssf3QerT8BrC-Z6yumZG-D_qTOUDYXXfvuLpFMf8OTRrPSwmsjqY_Mi5erw8gzaPoRKyuVpVj7axtA7KUmTXrmybDrDwoyuDelSiPJ37I3guFEdM&tag=1-1792120122-sp-1-uslhvrruzn-7edbb22c9029d44f&clientCacheKey=3x5fbf3mhfgrn2a_ececabc2&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3HiV6&ss=vpm"
                                    ],
                                    "maxBitrate": 3400,
                                    "avgBitrate": 294,
                                    "videoCodec": "v8-cape5-brt-v1",
                                    "width": 720,
                                    "height": 1280,
                                    "frameRate": 30.0,
                                    "quality": 1.92,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": 3.6137,
                                        "FRPost": -1.0,
                                        "NRPost": 3.6107,
                                        "kvqVersion": "v7",
                                        "srModelVersion": "4.0_720p_0",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.3109999895095825,
                                        "blur": 0.0746999979019165
                                    },
                                    "qualityType": "720p",
                                    "qualityLabel": "高清",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=e2211fadfb1fb7aa/ttExplain=HEVC_VenusV8_720P_高码率_2026-6 亮度V2档位/tt=v8L3HiV6",
                                    "hdrType": 0,
                                    "fileSize": 7678169,
                                    "bitratePattern": [
                                        706,
                                        285,
                                        706,
                                        119,
                                        131
                                    ],
                                    "minorInfo": "-b3f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -11.442,
                                    "makeupGain": 1.181,
                                    "realLoudness": -10.949,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "volumeInfo": {
                                        "loudness": -11.2,
                                        "th": -21.7,
                                        "lra": 2.3,
                                        "lraTh": -31.7,
                                        "lraLow": -12.9,
                                        "lraHigh": -10.6,
                                        "tp": 0.7,
                                        "chCorr": 1.0
                                    },
                                    "colorInfo": {
                                        "yMean": 175.8169,
                                        "yMeanMax": 176.9546,
                                        "yMeanMin": 173.9479,
                                        "bright": 2.8424,
                                        "contrast": 3.4262,
                                        "saturation": 2.7366
                                    }
                                },
                                {
                                    "id": 8,
                                    "url": "http://v1.kwaicdn.com/ksc2/i57x128Ly6PbzkilD1Wsk5KOEdVjSji3rX5VIjqYUYFKTSTA8ifyLRGWdZO6-YLc_J7Lx9PZJ9fRrxB2DUjs_Bsi0PuTFnuZQ6-pACMeYEOA79FFii7_4ex0N4K5eOrN.mp4?pkey=AAUe1_GosnGKSd-2Wn5b35dOwOQWPoj4EX-KZgcHtsnOXYoU6fxaMVMo9bFnK3QSn_hgVgoQ-z8ldgmE6VLuRPPZKHUbFA6ig9ptNkPfFBra-gPYtF5cWr9Yiku9E1o1yEI&tag=1-1792120122-sp-0-z1ce9msbft-8bdc91bd8c977f5d&clientCacheKey=3x5fbf3mhfgrn2a_d6345c0b&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3MiV6&ss=vpm",
                                    "backupUrl": [
                                        "http://v22.kwaicdn.com/ksc1/UD-FiWJJ8s95N51JLYLTCCap0C3IoAnlyXUWjdPTGN1bdGyde9Eg3aHuqTceeC89GrmAsGRANFNQ9HZ_3Ih7kBJ4FEVuE9VvAkQjQQxt-2A72hy48ip2HmiLYjX2SU6s.mp4?pkey=AAX0T4CGQsTPD89IFcO1BGJ8f2wBXdH-JWiLYO774-APZPURuEX45-e0llXAiOjPKoriBmseXYAkdlzPWs_NvOzt0B1ZdiOsgGOxIkPZtu6OaewhIvgi6bzbztxzqlXPwTc&tag=1-1792120122-sp-1-inpftm5nmt-ce2eb107b1348101&clientCacheKey=3x5fbf3mhfgrn2a_d6345c0b&di=2f12eddd&bp=10321&kwai-not-alloc=35&tt=v8L3MiV6&ss=vpm"
                                    ],
                                    "maxBitrate": 2100,
                                    "avgBitrate": 205,
                                    "videoCodec": "v8-cape5-brt-v1",
                                    "width": 576,
                                    "height": 1024,
                                    "frameRate": 30.0,
                                    "quality": 1.4,
                                    "kvqScore": {
                                        "FR": -1.0,
                                        "NR": 3.5018,
                                        "FRPost": -1.0,
                                        "NRPost": 3.5186,
                                        "kvqVersion": "v7",
                                        "srModelVersion": "4.0_576p_0",
                                        "nnvcScore": -1.0,
                                        "sharpness": 0.2881999909877777,
                                        "blur": 0.09030000120401382
                                    },
                                    "qualityType": "576p",
                                    "qualityLabel": "标清",
                                    "featureP2sp": false,
                                    "p2spCode": "{\"fRsn\":0,\"fixOpt\":-1,\"schTask\":\"\",\"schCode\":-1,\"schRes\":\"\",\"pushTask\":\"v=0&p=0&s=0&d=0\",\"pushCode\":-1}",
                                    "hidden": false,
                                    "disableAdaptive": false,
                                    "defaultSelect": false,
                                    "comment": "videoId=e2211fadfb1fb7aa/ttExplain=HEVC_VenusV8_576P_高码率_2026-6 亮度V2档位/tt=v8L3MiV6",
                                    "hdrType": 0,
                                    "fileSize": 5361329,
                                    "bitratePattern": [
                                        482,
                                        196,
                                        482,
                                        95,
                                        93
                                    ],
                                    "minorInfo": "-b1f1",
                                    "agc": true,
                                    "mute": false,
                                    "oriLoudness": -11.442,
                                    "makeupGain": 1.181,
                                    "realLoudness": -10.949,
                                    "realNormalizeGain": 1.0,
                                    "normalizeGain": 1.0,
                                    "volumeInfo": {
                                        "loudness": -11.2,
                                        "th": -21.7,
                                        "lra": 2.3,
                                        "lraTh": -31.7,
                                        "lraLow": -12.9,
                                        "lraHigh": -10.6,
                                        "tp": 0.7,
                                        "chCorr": 1.0
                                    },
                                    "colorInfo": {
                                        "yMean": 175.6661,
                                        "yMeanMax": 176.9584,
                                        "yMeanMin": 173.7079,
                                        "bright": 2.8784,
                                        "contrast": 3.4395,
                                        "saturation": 2.7261
                                    }
                                }
                            ]
                        }
                    ],
                    "playInfo": {
                        "bizType": 0,
                        "cdnTimeRangeLevel": 0,
                        "strategyBus": "{\n  \"isFreeNode\" : 0,\n  \"photoScore\" : {\n    \"adNotserialScore\" : 0,\n    \"commonLightnessScore\" : 9,\n    \"gmvClarityScore\" : 1,\n    \"commonLightness2Score\" : 0,\n    \"commonClarity3Score\" : 1,\n    \"commonClarityScore\" : 6,\n    \"gmvClarity2Score\" : 4,\n    \"commonKs1080pScore\" : 10,\n    \"commonLoudScore\" : 0,\n    \"commonPunishScore\" : 0,\n    \"commonBrightScore\" : 0,\n    \"commonStarScore\" : 0,\n    \"commonClarity2Score\" : 10,\n    \"adPostScore\" : 1,\n    \"commonMarkScore\" : 0,\n    \"commonGovScore\" : 0,\n    \"commonNb1080pScore\" : 0,\n    \"commonEqualizerScore\" : 0,\n    \"commonSharpScore\" : 0,\n    \"adRdScore\" : 3000,\n    \"gmvPostScore\" : 1,\n    \"commonRdScore\" : 3000,\n    \"commonLpmScore\" : 9\n  }\n}"
                    },
                    "videoFeature": {
                        "blurProbability": 0.046875,
                        "blockyProbability": 0.09445802122354507,
                        "avgEntropy": 11.086920976638794,
                        "mosScore": 0.6827799677848816,
                        "yMean": 172.23767,
                        "yMeanMax": 173.67845,
                        "yMeanMin": 22.82753,
                        "contrast": 0.00051395,
                        "overExposed": 0.000022432208,
                        "capSrc": 2.0861625e-8
                    },
                    "audioFeature": {
                        "audioQuality": 80.0113,
                        "musicProbability": 0.0,
                        "dialogProbability": 0.9999,
                        "backgroundSoundProbability": 0.0,
                        "stereophonicRichness": 0.0,
                        "audioClip": 0.0,
                        "audioSnr": 29.9081,
                        "effectiveBandwidthInHz": 10427.545
                    }
                },
                "main_mv_urls": [
                    {
                        "cdn": "v1.kwaicdn.com",
                        "url": "http://v1.kwaicdn.com/ksc1/vCULPm5tcHpoEU8J0JtkIMlVuQiUSXTiMFPqlAykoy_--tkFyJXJyfvGyo4WZvENl0ZWnf3g3m4-DOFw1WxqNZQKJh2NmJqc6UMBFrWwh73i8ZsKrpxphX5wZWzR9fqkJgqdEqsuUGlHqGNx-bcs55PHgJpxuLQS4kqyDILyGvOhTdu_7WzyMWskPftkI979.mp4?pkey=AAU-7ZEFibOj5FC51BClntK8r0FWc8tZqX42WEyJXk_dKPoJNLJ_i_OjYYtF5ijPIe5yGKXEGN-VAeU73SqiphqlPUyuf2FY-C0DNWk04g9VhV27QbZWW7j1RZqWuQQYsxc&tag=1-1792120122-sp-0-h1hwlslly4-5e9faa929b7bd298&clientCacheKey=3x5fbf3mhfgrn2a_b.mp4&tt=b&di=2f12eddd&bp=10321"
                    },
                    {
                        "cdn": "v22.kwaicdn.com",
                        "url": "http://v22.kwaicdn.com/ksc1/vCULPm5tcHpoEU8J0JtkIMlVuQiUSXTiMFPqlAykoy_--tkFyJXJyfvGyo4WZvENl0ZWnf3g3m4-DOFw1WxqNZQKJh2NmJqc6UMBFrWwh73i8ZsKrpxphX5wZWzR9fqkJgqdEqsuUGlHqGNx-bcs55PHgJpxuLQS4kqyDILyGvOhTdu_7WzyMWskPftkI979.mp4?pkey=AAX6dAb4zJyAHXXlReGt1CtqMHqXUMRKeCIgwDs-QaOMAztZtf0vU9M78PHbZwms1EMM4KgfIBS2IfL57QL9GpMHzQcCfrfv63ucT89mPHOCt2XN-GN_bPCVNiTIboDP-3E&tag=1-1792120122-sp-1-mkzueefedf-a0dbdc9d3c9a96a2&clientCacheKey=3x5fbf3mhfgrn2a_b.mp4&tt=b&di=2f12eddd&bp=10321"
                    }
                ],
                "cover_thumbnail_urls": [
                    {
                        "cdn": "ws2.a.kwimgs.com",
                        "url": "http://ws2.a.kwimgs.com/upic/2026/07/26/14/BMjAyNjA3MjYxNDU0MThfMTI2NzAxNjIwOV8yMDM0MTcyODgxNzVfMV8z_hd_Bf039bd0df993be043facf57fa2afca9a.kvif?tag=1-1792120122-sp-0-rxjedflw2x-66be5fa6f818a52a&clientCacheKey=3x5fbf3mhfgrn2a_hd.kvif&di=2f12eddd&bp=10321"
                    },
                    {
                        "cdn": "tx2.a.kwimgs.com",
                        "url": "http://tx2.a.kwimgs.com/upic/2026/07/26/14/BMjAyNjA3MjYxNDU0MThfMTI2NzAxNjIwOV8yMDM0MTcyODgxNzVfMV8z_hd_Bf039bd0df993be043facf57fa2afca9a.kvif?tag=1-1792120122-sp-1-hofzguqzl8-ed18e6d1ff8be701&clientCacheKey=3x5fbf3mhfgrn2a_hd.kvif&di=2f12eddd&bp=10321"
                    }
                ],
                "ff_cover_thumbnail_urls": [
                    {
                        "cdn": "ws2.a.kwimgs.com",
                        "url": "http://ws2.a.kwimgs.com/upic/2026/07/26/14/BMjAyNjA3MjYxNDU0MThfMTI2NzAxNjIwOV8yMDM0MTcyODgxNzVfMV8z_ff_Bed6f5245a9881d0ac7f2ec116d222b6c.kvif?tag=1-1792120122-sp-0-ss3njfztrd-1eeb113d04a16396&clientCacheKey=3x5fbf3mhfgrn2a_ff.kvif&di=2f12eddd&bp=10321"
                    },
                    {
                        "cdn": "tx2.a.kwimgs.com",
                        "url": "http://tx2.a.kwimgs.com/upic/2026/07/26/14/BMjAyNjA3MjYxNDU0MThfMTI2NzAxNjIwOV8yMDM0MTcyODgxNzVfMV8z_ff_Bed6f5245a9881d0ac7f2ec116d222b6c.kvif?tag=1-1792120122-sp-1-goepxgj5qm-8be26b7818775db6&clientCacheKey=3x5fbf3mhfgrn2a_ff.kvif&di=2f12eddd&bp=10321"
                    }
                ],
                "us_c": 0,
                "comment_count": 232,
                "slideCommentEntryDisabled": false,
                "frameStyle": 0,
                "kwaiId": "shuolishi008",
                "verified": false,
                "following": 0,
                "user_name": "小坚看世界",
                "user_sex": "M",
                "headurls": [
                    {
                        "cdn": "p22.a.yximgs.com",
                        "url": "http://p22.a.yximgs.com/uhead/AB/2021/12/08/13/BMjAyMTEyMDgxMzU3MDlfMTI2NzAxNjIwOV8yX2hkMzI1XzgwNQ==_s.jpg"
                    },
                    {
                        "cdn": "p4.a.yximgs.com",
                        "url": "http://p4.a.yximgs.com/uhead/AB/2021/12/08/13/BMjAyMTEyMDgxMzU3MDlfMTI2NzAxNjIwOV8yX2hkMzI1XzgwNQ==_s.jpg"
                    }
                ],
                "us_l": true,
                "location": {},
                "time": "2026-07-26 14:54:54",
                "timestamp": 1785048894210,
                "originalPhotoId": "3x5fbf3mhfgrn2a",
                "caption": "#知识播种计划  #老铁知识百科 最危险的十个国家",
                "like_count": 4521,
                "photo_id": 5226990520550271723,
                "forward_count": 0,
                "view_count": 317075,
                "share_count": 583,
                "photo_status": 0,
                "shareGuide": {
                    "photoShareGuide": false,
                    "playTimes": 2,
                    "minPlayDurationInSeconds": 15,
                    "textDisplayDurationInSeconds": 4
                },
                "us_d": 0,
                "share_info": "userId=3xuqqmmbxq6x3fw&photoId=3x5fbf3mhfgrn2a",
                "forward_stats_params": {
                    "et": "1_i/0_sp0"
                },
                "enableShareToStory": true,
                "recoTags": [],
                "soundTrack": {
                    "name": "小坚看世界的作品原声",
                    "duration": 208,
                    "user": {
                        "kwaiId": "shuolishi008",
                        "following": false,
                        "user_id": 1267016209,
                        "user_name": "小坚看世界",
                        "profilePagePrefetchInfo": {
                            "profilePageType": 1
                        },
                        "headurl": "http://p22.a.yximgs.com/uhead/AB/2021/12/08/13/BMjAyMTEyMDgxMzU3MDlfMTI2NzAxNjIwOV8yX2hkMzI1XzgwNQ==_s.jpg",
                        "user_sex": "M",
                        "eid": "3xuqqmmbxq6x3fw",
                        "visitorBeFollowed": false,
                        "headurls": [
                            {
                                "cdn": "p22.a.yximgs.com",
                                "url": "http://p22.a.yximgs.com/uhead/AB/2021/12/08/13/BMjAyMTEyMDgxMzU3MDlfMTI2NzAxNjIwOV8yX2hkMzI1XzgwNQ==_s.jpg"
                            },
                            {
                                "cdn": "p4.a.yximgs.com",
                                "url": "http://p4.a.yximgs.com/uhead/AB/2021/12/08/13/BMjAyMTEyMDgxMzU3MDlfMTI2NzAxNjIwOV8yX2hkMzI1XzgwNQ==_s.jpg"
                            }
                        ]
                    },
                    "photoId": 5226990520550271723,
                    "imageUrls": [
                        {
                            "cdn": "tx2.a.yximgs.com",
                            "url": "http://tx2.a.yximgs.com/bs2/ost/MjAzNDE3Mjg4MTc1XzEyNjcwMTYyMDk.jpg"
                        },
                        {
                            "cdn": "hw.a.yximgs.com",
                            "url": "http://hw.a.yximgs.com/bs2/ost/MjAzNDE3Mjg4MTc1XzEyNjcwMTYyMDk.jpg"
                        }
                    ],
                    "avatarUrls": [
                        {
                            "cdn": "tx2.a.yximgs.com",
                            "url": "http://tx2.a.yximgs.com/bs2/ost/MjAzNDE3Mjg4MTc1XzEyNjcwMTYyMDk.jpg"
                        },
                        {
                            "cdn": "hw.a.yximgs.com",
                            "url": "http://hw.a.yximgs.com/bs2/ost/MjAzNDE3Mjg4MTc1XzEyNjcwMTYyMDk.jpg"
                        }
                    ],
                    "audioUrls": [
                        {
                            "cdn": "tx2.a.yximgs.com",
                            "url": "http://tx2.a.yximgs.com/bs2/ost/MjAzNDE3Mjg4MTc1XzEyNjcwMTYyMDk.m4a"
                        },
                        {
                            "cdn": "hw.a.yximgs.com",
                            "url": "http://hw.a.yximgs.com/bs2/ost/MjAzNDE3Mjg4MTc1XzEyNjcwMTYyMDk.m4a"
                        }
                    ],
                    "artist": "小坚看世界",
                    "id": "5xa3vuqm7gk9cy4",
                    "type": 9,
                    "audioType": 1,
                    "loudness": -15.0,
                    "finalStatus": 0,
                    "genreId": 0,
                    "isOffline": false,
                    "hasCopyright": true,
                    "disableEnhancedEntry": true
                },
                "tag_hash_type": 1,
                "tags": [],
                "sameFrame": {
                    "allow": true,
                    "availableDepth": 7
                },
                "adminTags": [],
                "photoTextLocationInfo": {
                    "leftRatio": 0.06759,
                    "topRatio": 0.68541,
                    "widthRatio": 0.8574,
                    "heightRatio": 0.12708
                },
                "user_id": 1267016209,
                "exp_tag": "1_i/0_sp0",
                "ext_params": {
                    "mtype": 3,
                    "color": "E0C8BB",
                    "w": 720,
                    "sound": 208420,
                    "h": 1280,
                    "interval": 30,
                    "video": 208433
                },
                "serverExpTag": "feed_photo|5226990520550271723|1267016209|1_i/0_sp0",
                "profilePagePrefetchInfo": {
                    "profilePageType": 1
                },
                "followShoot": {
                    "isLipsSyncPhoto": false
                },
                "feedLogCtx": {
                    "stidContainer": "CkMxfDIwMTAxODc0NTU2MjM3MDAyMjV8cGhvdG86NTIyNjk5MDUyMDU1MDI3MTcyM3x7InBnIjoic3AifXx7InIiOjB9",
                    "stExParams": "",
                    "logParams": "{}"
                }
            }
        ],
        "host-name": "public-bjzey-c34-kce-node1223.idchb1az3.hb1.kwaidc.com"
    }
}
```