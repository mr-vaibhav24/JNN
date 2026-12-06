# Complaint categories

The official list of the Nagar Nigam portal ([samadhan.jaipurmc.org](https://samadhan.jaipurmc.org/ComplaintRegistrationByWebsite/AddComplaintRegistrationByWebsite)), read on 2026-12-06.

- **34 categories, 181 sub-categories.**
- **Code:** `N101` is the portal's category 101; `N101_10` is its sub-category 10. So a complaint can later be sent to the portal without guessing.
- **The file:** `apps/api/app/data/nigam_categories.json`. It keeps the portal's exact words (`portal`) next to tidied English and Hindi.
- **Day and night:** categories marked ✓ count their time limits round the clock.
- **Neha:** `apps/voice-ai/agent/topics.py` turns the caller's words into these codes. When only the kind is clear ("safai karwani hai"), Neha asks one short question with the common choices.
- **If the portal changes:** read the list again, rebuild the file, and run the tests. A test checks that every code Neha uses is in the file.

## N101 · Cleaning: road, drain, small dead animal · सफ़ाई: सड़क, नाली, छोटा मृत पशु

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N101_1` | Remove garbage | कचरा हटवाना है |
| `N101_2` | The sweeper (jamadar) does not work | जमादार काम नहीं करता |
| `N101_3` | Dirty water is flowing on the road | रोड पर गन्दा पानी बह रहा है |
| `N101_4` | Small animal is dead | छोटा जानवर मरा हुआ है |
| `N101_5` | Garbage collector dumps garbage in front of the house | जमादार कचरा घर से सामने डालता है |
| `N101_6` | Gravel is lying on the road | बजरी रोड पर पड़ी हुई है उठवाए |
| `N101_7` | Clean a dirty street | गन्दी गली की सफाई करनी है |
| `N101_8` | Pile of garbage | कचरे का ढेर पड़ा है |
| `N101_9` | Drain cleaning | नाली की सफाई करनी है |
| `N101_10` | Dog is dead | कुत्ता मर गया है |
| `N101_11` | Monkey is dead | बन्दर मर गया है |
| `N101_12` | Pig is dead | सूअर मर गया है |
| `N101_13` | Cat is dead | बिल्ली मर गई है |
| `N101_14` | Building material is lying on the road | बिल्डिंग मटेरियल डाल रखा है |
| `N101_15` | Road needs cleaning | रोड की सफाई करनी है |
| `N101_16` | Remove debris from the road | रोड पर से मलवा हटवाना है |
| `N101_17` | Garbage on a vacant plot | खाली प्लाट पर कचरा पड़ा हुआ है |
| `N101_18` | Other | अन्य |
| `N101_215` | Dustbin not cleaned | कचरा पेटी की सफाई |
| `N101_216` | Open defecation | खुले में शौच |
| `N101_220` | Yellow spot (public urination) | खुले में पेशाब करना |

## N102 · Sewer, drain and road repair · सीवर, नाली और सड़क मरम्मत · ✓ day and night

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N102_19` | Potholes in the road | रोड में गड्डे पड़े हुए है |
| `N102_20` | Repair the sewer line | सीवर लाइन रिपेयर करावे |
| `N102_21` | Manhole or ferro cover is broken | मेन होल / फेरो कवर टूट गया है |
| `N102_22` | Build a road | रोड़ बनवानी है |
| `N102_23` | Drain debris is lying on the road | नाले का मलबा पड़ा हुआ है |
| `N102_24` | Chamber lid has sunk | चैम्बर का ढक्कन दबा हुआ है |
| `N102_25` | Boring is faulty | बोरिंग ख़राब है |
| `N102_26` | Clean the big drain (nala) | नाले की सफाई करवानी है |
| `N102_27` | Build a new park | न्यू पार्क बनवाना है |
| `N102_28` | Other | अन्य |
| `N102_181` | Clean the chamber | चेम्बर की सफाई करवानी है |

## N103 · Dead animal · मृत पशु · ✓ day and night

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N103_29` | Animal is dead | जानवर मर गया है |
| `N103_30` | Cow is dead | गाय मर गई है |
| `N103_31` | Bull is dead | बैल मर गया |
| `N103_32` | Horse is dead | घोडा मर गया है |
| `N103_33` | Calf is dead | गाय का बच्चा मर गया है |
| `N103_34` | Other | अन्य |

## N104 · Stray cattle and dairies · आवारा मवेशी और डेयरी · ✓ day and night

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N104_35` | Stray cattle | आवारा मवेशियों की समस्या |
| `N104_36` | Unauthorised dairy | अनाधिकृत डेयरी गतिविधि |
| `N104_37` | Stray or aggressive bull: help needed | आवारा / आक्रामक सांड - सहायता की आवश्यकता है |
| `N104_38` | Other cattle problem | अन्य मवेशी और पशुधन संबंधी मामले |

## N105 · Garden and park · उद्यान और पार्क

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N105_39` | Plants in the park are not watered | पार्क में पानी नहीं दिया जाता |
| `N105_40` | Park needs upkeep | पार्क का रखरखाव करे |
| `N105_41` | Footpath in the park is broken | पार्क में फूटपाथ टूट गई है |
| `N105_42` | Play equipment is damaged | खेल के साधन ख़राब हो चुके है |
| `N105_43` | Park is not clean | पार्क में सफाई नहीं होती है |
| `N105_44` | Tubewell is faulty | टूबवेल ख़राब है |
| `N105_45` | Trees in the park need trimming | पार्क मे पेड़ों की छटाई करवानी है |
| `N105_46` | Trees have fallen | पेड़ गिर गए है |
| `N105_47` | Fountain is not working | फवारे ख़राब है |
| `N105_48` | Build a new park | नया पार्क बनवाना है |
| `N105_49` | Other | अन्य |
| `N105_151` | Gym equipment needs repair | जिम के उपकरण खराब है |

## N106 · Street light (FRT) · स्ट्रीट लाइट (FRT)

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N106_50` | Tube light is not working | टी एल ख़राब हो गई है |
| `N106_51` | Sodium light is not working | सोडियम लाइट खराब है |
| `N106_52` | Sodium light stays on all day | सोडियम लाइट दिन में भी जलती रहती है |
| `N106_53` | Sodium light wire is broken | सोडियम लाइट का वायर टूट गया है |
| `N106_54` | Illegal connection from a sodium light | सोडियम लाइट से अवैध कनेक्शन ले रखा है |
| `N106_55` | Park lights are not working | पार्क की लाइट्स बंद है |
| `N106_56` | Whole street's lights are off | पूरी गली की लाइट बंद है |
| `N106_57` | Tube light and sodium light not working | टूबलाइट एंड सोडियम लाइट ख़राब है |
| `N106_184` | A switch is needed | स्वीच लगवाना है |
| `N106_185` | Light points the wrong way | लाइट का डायरैक्शन सही करवाना है |
| `N106_186` | Other | अन्य |

## N107 · Illegal construction · अवैध निर्माण

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N107_58` | Illegal construction is going on | अवैध निर्माण हो रहा है |
| `N107_59` | Basement built without permission | बिना अनुमति बेसमेंट निर्माण |
| `N107_60` | Road cut without permission | बिना परमिशन रोड कटिंग |
| `N107_61` | House built without zero set-back | बिना ० सेट बैक छोडे मकान बना रहे है |
| `N107_62` | Platform (chabutra) built on the road without permission | रोड पर बिना परमिशन के चबूतरा बना रहे है |
| `N107_63` | Illegal business in a residential area | आवासीय क्षेत्र में अवैध वाणिज्यिक गतिविधियाँ |
| `N107_64` | Illegal complex being built | अवैध काम्प्लेक्स बना रहे है |
| `N107_65` | Other | अन्य |

## N108 · Encroachment · अतिक्रमण

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N108_66` | Encroachment on Nagar Nigam land | नगर निगम भूमि पर अतिक्रमण |
| `N108_67` | Encroachment on government land | सरकारी भूमि पर अतिक्रमण |
| `N108_68` | Encroachment | अतिक्रमण |
| `N108_69` | Encroachment on garden land | उद्यान भूमि पर अतिक्रमण कर रखा है |
| `N108_70` | Remove roadside stalls and carts | रोड से थड़ी ठेले हटवाने है |
| `N108_71` | Shop goods kept outside the shop | दुकान के आगे तक सामान रख रखा है |
| `N108_72` | Shop set up on the road | रोड पर दुकान लगा रखी है |
| `N108_73` | Other | अन्य |

## N109 · New street light · नई स्ट्रीट लाइट

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N109_74` | Install a new LED light | नई एल इ डी लगवानी है |
| `N109_75` | Other | अन्य |

## N110 · Stray dogs, monkeys and pigs · आवारा कुत्ते, बंदर और सूअर · ✓ day and night

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N110_76` | Stray dogs | आवारा कुत्तों से संबन्धित समस्याएं |
| `N110_77` | Monkeys | बंदरों से संबन्धित समस्याएं |
| `N110_78` | Stray pigs | आवारा सूअर संबन्धित समस्याएं |
| `N110_79` | Aggressive dog: help needed | आक्रामक कुत्ता -सहायता की आवश्यकता है |
| `N110_80` | Other stray animal problem | आवारा जानवरों संबन्धित अन्य समस्याएं |

## N111 · Zone and other · ज़ोन और अन्य

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N111_81` | House is about to collapse | जर्जर मकान गिरने वाला है |
| `N111_82` | Too much money asked for parking | पार्किंग के ज्यादा पैसे मांग रहे है |
| `N111_83` | Remove a dairy booth | डेरी बूथ हटवाना है |
| `N111_84` | Illegal library opened | अवैध लाइब्रेरी खोल रखी है |
| `N111_85` | Goods sold in plastic polythene bags | प्लास्टिक की पोलोथिन में सामान बेचा जा रहा है |
| `N111_86` | Illegal marriage hall | अवैध मैरिज हॉल चल रहा है |
| `N111_87` | Water cooler needs repair | वाटर कूलर ख़राब है |
| `N111_88` | Illegal hoardings being put up | अवैध होर्डिंग बोर्ड लगाए जा रहे है |
| `N111_89` | Colony main gate is broken | कॉलोनी का मैन गेट टूटा हुआ है |
| `N111_90` | Noise from a factory | कारखाने से ध्वनि प्रदूषण हो रहा है |
| `N111_91` | Boring or handpump at the cremation ground is faulty | श्मशान के बोरिंग / हैंडपंप खराब है |
| `N111_92` | Other | अन्य |

## N113 · Door-to-door garbage collection · घर-घर कचरा संग्रह

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N113_104` | Garbage not picked up from the house | घर से कचरा नहीं उठता है |
| `N113_105` | Garbage not picked up from the depot | कचरा डिपो से कचरा नहीं उठता है |
| `N113_106` | Empty the dustbin outside the colony | कॉलोनी के बाहर की डस्टबिन खाली करवानी है |
| `N113_107` | Garbage vehicle does not come | कचरे वाली गाडी नहीं आ रही है |
| `N113_108` | Garbage vehicle does not come on time | कचरे वाली गाडी समय पर नहीं आती है |
| `N113_109` | Garbage vehicle does not play its song | कचरे वाली गाडी पर गाना नहीं बजता है |
| `N113_110` | Garbage vehicle does not stop | कचरे की गाडी नहीं रूकती है तेजी से चली जाती है |
| `N113_111` | Helper does not come | हैल्पर नहीं आता है |
| `N113_112` | Driver asks for money | गाडी वाला पैसे मांगता है |
| `N113_113` | Helper does not pick up garbage | हैल्पर कचरा नहीं उठता है |
| `N113_114` | Other | अन्य |

## N114 · LED street light (ESCO) · एलईडी स्ट्रीट लाइट (ESCO)

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N114_115` | LED light is not working | एल ई डी ख़राब है |
| `N114_116` | LED light stays on all day | एल ई डी लाइट दिन में भी जलती रहती है |
| `N114_117` | Park LED light is not working | पार्क की एल ई डी लाइट खराब है |
| `N114_118` | A switch is needed | स्विच लगवाना है |
| `N114_119` | LED light points the wrong way | एल ई डी लाइट का डायरेक्शन सही करवाना है |
| `N114_120` | Whole street's LED lights are off | पूरी गली की एल ई डी लाइट बंद है |
| `N114_121` | Other | अन्य |
| `N114_188` | LED light wire is broken | एल ई डी लाइट का वायर टूट गया है |

## N116 · Sewer · सीवर · ✓ day and night

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N116_130` | Clean the sewer line | सीवर लाइन की सफाई करवानी है |
| `N116_131` | Other | अन्य |

## N118 · House tax · गृह कर

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N118_146` | Tax receipt not received | टैक्स की रसीद प्राप्त नहीं हुई |
| `N118_147` | Problem with tax calculation | कर गणना की समस्या |
| `N118_191` | Other | अन्य |

## N119 · Birth and death certificates · जन्म-मृत्यु प्रमाणपत्र

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N119_148` | Certificate not received | प्रमाणपत्र प्राप्त नहीं हुआ |
| `N119_149` | Add a name to a certificate | प्रमाणपत्र में नाम जोड़ें |
| `N119_192` | Other | अन्य |

## N120 · Health · स्वास्थ्य

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N120_150` | Health problem | स्वास्थ्य संबन्धित |
| `N120_193` | Other | अन्य |

## N122 · Planning II (patta) · योजना शाखा II (पट्टा)

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N122_178` | Patta (land title) | पट्टा संबन्धित |
| `N122_179` | Name transfer | नाम हस्तान्तरण |
| `N122_194` | Other | अन्य |

## N123 · NULM (livelihood mission) · एनयूएलएम (आजीविका मिशन)

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N123_180` | NULM matter | एन यू एल एम संबन्धित |
| `N123_195` | Other | अन्य |

## N125 · Revenue · राजस्व

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N125_152` | Revenue matter | राजस्व संबन्धित |
| `N125_197` | Other | अन्य |

## N126 · Hoardings · होर्डिंग

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N126_153` | Illegal hoardings being put up | अवैध होर्डिंग बोर्ड लगाये जा रहा है |
| `N126_198` | Other | अन्य |

## N127 · Staff matters (Karmik) · कार्मिक

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N127_160` | Staff matter | कार्मिक संबन्धित |
| `N127_199` | Other | अन्य |

## N128 · Licences · लाइसेंस

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N128_154` | Illegal mobile tower being put up | अवैध मोबाइल टावर लगाया जा रहा है |
| `N128_162` | Lease deed | लीज डीड |
| `N128_200` | Other | अन्य |

## N129 · Planning I (patta) · योजना शाखा I (पट्टा)

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N129_155` | Patta (land title) | पट्टा संबन्धित |
| `N129_156` | Name transfer | नाम हस्तान्तरण |

## N130 · Lease · लीज़

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N130_161` | Name transfer | नाम हस्तान्तरण |
| `N130_163` | Lease calculation | लीज गणना |
| `N130_201` | Other | अन्य |

## N134 · Malaria and mosquitoes · मलेरिया और मच्छर

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N134_165` | Spray medicine (anti-larva) | दवाई का छिड़काव करवाना है |
| `N134_166` | Fogging needed | फोगिंग करवाना है |
| `N134_204` | Other | अन्य |

## N136 · Handpump and boring (XEN HQ) · हैंडपंप और बोरिंग (XEN मुख्यालय)

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N136_175` | Handpump repair | हेंडपम्प रिपेयरिंग |
| `N136_176` | Boring repair | बोरिंग रिपेयरिंग |
| `N136_205` | Other | अन्य |

## N138 · Slaughter house and meat shops · बूचड़खाना और मीट की दुकान

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N138_177` | Illegal meat being sold | अवैध मीट बेचा जा रहा है |

## N146 · Construction and demolition waste · निर्माण और तोड़फोड़ का मलबा

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N146_211` | Gravel is lying on the road | बजरी रोड पर पड़ी है |
| `N146_212` | Construction material on the road | निर्माण सामग्री रोड पर पड़ी है |
| `N146_213` | Other | अन्य |
| `N146_260` | Illegal dumping of construction and demolition waste | निर्माण एंड तोड़फोड़ के मलवे की अवैध डंपिंग |

## N147 · Public toilet · सार्वजनिक शौचालय

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N147_217` | No electricity in the public toilet | सार्वजनिक शौचालय में लाइट की समस्या |
| `N147_218` | No water in the public toilet | सार्वजनिक शौचालय में पानी की समस्या |
| `N147_219` | Public toilet needs cleaning | सार्वजनिक शौचालय की सफाई |
| `N147_221` | Public toilet is blocked | सार्वजनिक शौचालय अवरुद्ध है |

## N148 · Street light (JMC) · स्ट्रीट लाइट (नगर निगम)

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N148_224` | Sodium light is not working | सोडियम लाइट खराब है |
| `N148_225` | LED light is not working | एल ई डी लाइट ख़राब है |
| `N148_226` | Tube light is not working | ट्यूब लाइट खराब है |
| `N148_227` | Phase wire is faulty | फेज वायर ख़राब है |
| `N148_228` | Park lights are not working | पार्क की लाइट बंद है |
| `N148_229` | Light points the wrong way | लाइट का डायरेक्शन सही करना है |
| `N148_230` | Street light stays on all day | रोड लाइट दिन में भी जल रही है |
| `N148_231` | Illegal connection from a street light | रोड़ लाइट से अवैध कनेक्शन ले लिया है |
| `N148_232` | Whole street's lights are off | पूरी गली की लाइट बंद है |
| `N148_233` | Other | अन्य |

## N149 · Street light switch (CCMS) · स्ट्रीट लाइट स्विच (CCMS)

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N149_222` | Switch is faulty | स्विच खराब है |
| `N149_223` | A new switch is needed | नया स्विच लगाना है |

## N158 · Smart City light · स्मार्ट सिटी लाइट

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N158_257` | Lights are off | लाइट बंद है |
| `N158_258` | Light wire is broken | लाइट का वायर टूटा हुआ है |
| `N158_259` | Other | अन्य |

## N159 · Fire · अग्निशमन · ✓ day and night

| Code | English | हिंदी |
| :--- | :--- | :--- |
| `N159_261` | Fire NOC | फायर एन ओ सी से सम्बंधित |
| `N159_262` | Fire equipment | फायर उपकरण से सम्बंधित |
| `N159_263` | Other | अन्य |
