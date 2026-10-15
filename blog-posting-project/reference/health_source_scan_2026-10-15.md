# 건강·공식 자료 사이트 접근 점검 (2026-10-15)

**목적**: 글쓰기 근거로 쓸 공식 자료 원천을 넓힌다. 기존에 쓰던 사이트(복지부·질병청·식약처·건보공단·심평원·약학정보원·서울대병원·서울아산병원·MSD 매뉴얼 등)는 제외했다.
**방법**: 후보 270곳의 robots.txt(Claude-User·ClaudeBot 기준, `scripts/fetch_page.py`와 같은 보수적 판정) → 홈 열기 → 내부 페이지 2개 열기 → 실패 시 www·http 변형 재시도 → 열린 곳 robots 재확인 → 실제 건강·제도 본문 페이지 약 40개 열어 보기. HTTP 요청 약 1,200회와 웹 검색 약 16회. 사이트 단위 판정이고, 개별 페이지의 최신성·정확성은 글 쓸 때 원문으로 다시 확인한다.
**한계**: 클라우드 환경(해외 IP, 추정)에서 본 결과라 사용자 PC에서는 열릴 수 있다. 연결 끊김·502 터널은 국내 사이트의 해외 IP 차단 때문일 가능성이 있으나 확인하지 못했다(추정). 판정 시점의 접속 상태이며 바뀔 수 있다.

## 결과 요약
- 본문까지 열림(내부 페이지 텍스트 확인): 101곳
- 홈만 확인(내부 본문 미확인): 13곳
- 열리나 본문이 빈약하거나 자바스크립트 렌더링: 62곳
- robots.txt가 AI 봇을 막음(열지 않음, 링크 거는 것은 가능): 29곳
- 접속 실패(502 터널·연결 끊김·403·인증서 오류): 65곳

## 실제 건강 본문을 열어 확인한 곳 (글 근거로 바로 쓸 수 있음)
- 대한피부과학회 진료정보(derma.or.kr/new/general/disease.php): 질환별 정의·원인·치료. 예: 여성형 탈모증(2012년 작성이라 최신 여부 확인 필요)
- 국가암정보센터(cancer.go.kr): 국가암검진 대상·주기·비용 안내, 암종별 정보. 페이지당 본문 1천~1.5천자
- 국세청(nts.go.kr/nts/cm/cntnts/cntntsView.do): 의료비·보험료 특별세액공제 등 연말정산 제도 안내. 국세상담센터(call.nts.go.kr)는 robots가 막음
- 대한의사협회지 JKMA(jkma.org)·KoreaMed Synapse(synapse.koreamed.org): 한국 논문 전문 열람. 예: 한국인의 두피모발 특성과 남성형탈모증(2013, 본문 2만 자 이상), 남성형 탈모 약물치료 리뷰(2020)
- 한국보건의료연구원(neca.re.kr): 의료기술재평가보고서(체외충격파 등)·연구보고서. 임상진료지침정보센터(guideline.or.kr)는 홈 위주
- 분당서울대병원(snubh.org) 건강상식, 인제대 일산백병원(paik.ac.kr) 질환정보: 질환별 환자 안내 6천~1만 자
- 국립정신건강센터(ncmh.go.kr): 우울증·자살 위험 신호 안내 1만 자 이상(게시 시점이 오래된 글 많음), 중앙자살예방센터(spckorea.or.kr)·생명존중희망재단(kfsp.or.kr)
- 금융감독원 파인(fine.fss.or.kr)·보험개발원(kidi.or.kr): 보험 가입·청구 안내, 참조순보험요율(일부 페이지는 오류 화면)
- 공공데이터포털(data.go.kr): 식약처 의약품안전사용서비스(DUR)·e약은요 등 API 상세 페이지. 통계청(kostat.go.kr)·국가법령정보센터(law.go.kr)·법제처(moleg.go.kr)
- 식품안전나라(foodsafetykorea.go.kr): 건강기능식품 기능성 원료·과다 섭취 주의 안내. 홈은 열리나 일부 상세 페이지는 연결이 끊김
- 해외: NHS(nhs.uk), MedlinePlus(medlineplus.gov), NCI(cancer.gov), EMA(ema.europa.eu, 의약품 EPAR 전문), NICE(nice.org.uk), PubMed(pubmed.ncbi.nlm.nih.gov, 검색 결과·초록), DermNet(dermnetnz.org), FDA(fda.gov)
- robots 차단 때문에 본문을 열 수 없는 대표: PMC 논문 본문(ncbi.nlm.nih.gov/pmc), 국세상담센터

## 분류별 전체 목록
### A. 본문까지 열림
- 정부부처: moe.go.kr(교육부), mogef.go.kr(성평등가족부), acrc.go.kr(국민권익위원회), nec.go.kr(선거? 건강)
- 법령·제도: moleg.go.kr(법제처), archives.go.kr(국가기록원)
- 세무: nts.go.kr(국세청)
- 통계: data.go.kr(공공데이터포털), kostat.go.kr(통계청)
- 금융·보험: kidi.or.kr(보험개발원)
- 보건기관: nih.go.kr(국립보건연구원), spckorea.or.kr(중앙자살예방센터), nmc.or.kr(국립중앙의료원), kihasa.re.kr(한국보건사회연구원), khealth.or.kr(한국건강증진개발원), neca.re.kr(한국보건의료연구원), cancer.go.kr(국가암정보센터), k-medi.or.kr(의료분쟁조정중재원), koiha.or.kr(의료기관평가인증원), konos.go.kr(장기이식관리센터), redcross.or.kr(대한적십자사), kirams.re.kr(한국원자력의학원), kahp.or.kr(한국건강관리협회), kohi.or.kr(한국보건복지인력개발원)
- 식품: foodsafetykorea.go.kr(식품안전나라), rda.go.kr(농촌진흥청), kfri.re.kr(한국식품연구원)
- 산업: kpbma.or.kr(한국제약바이오협회), kmdia.or.kr(한국의료기기산업협회), kcia.or.kr(대한화장품협회)
- 연구: guideline.or.kr(임상진료지침 정보센터), synapse.koreamed.org(KoreaMed Synapse), koreamed.org(KoreaMed), jkma.org(대한의사협회지), nl.go.kr(국립중앙도서관)
- 학회: koreanhypertension.org(대한고혈압학회), derma.or.kr(대한피부과학회), neurosurgery.or.kr(대한신경외과학회), pediatrics.or.kr(대한소아청소년과학회), karm.or.kr(대한재활의학회), kaoms.org(대한구강악안면외과학회), anesthesia.or.kr(대한마취통증의학회), kdha.or.kr(대한구강보건협회), emergency.or.kr(대한응급의학회), kafm.or.kr(대한가정의학회), kacd.or.kr(대한치과보존학회), kns.or.kr(한국영양학회)
- 의료단체: kha.or.kr(대한병원협회), akom.org(대한한의사협회), dietitian.or.kr(대한영양사협회), kpta.or.kr(대한물리치료사협회)
- 병원: snubh.org(분당서울대병원), hyumc.com(한양대병원), ajoumc.or.kr(아주대병원), cnuh.com(전남대병원), inha.com(인하대병원), brmh.org(서울시보라매병원), kosinmed.or.kr(고신대복음병원), schmc.ac.kr(순천향대병원), paik.ac.kr(서울백병원), yumc.ac.kr(영남대병원), damc.or.kr(동아대병원), knuh.or.kr(경북대병원)
- 해외기관: medlineplus.gov(MedlinePlus), fda.gov(FDA), ncbi.nlm.nih.gov(PMC), nhs.uk(NHS), aao.org(AAO), diabetes.org(ADA), ema.europa.eu(EMA), cancer.gov(NCI), mhlw.go.jp(일본 후생노동성), nice.org.uk(NICE), rarediseases.org(NORD), merckmanuals.com(Merck Manuals), orpha.net(Orphanet), ecdc.europa.eu(ECDC), health.clevelandclinic.org(Cleveland Clinic Health), patient.info(Patient.info), cancerresearchuk.org(CRUK), health.harvard.edu(Harvard Health), stanfordhealthcare.org(Stanford Medicine), efsa.europa.eu(EFSA), pmda.go.jp(일본 PMDA), arthritis.org(Arthritis Foundation), thyroid.org(American Thyroid), acog.org(ACOG), nhsinform.scot(NHS inform), worldbank.org(World Bank health), psoriasis.org(National Psoriasis), dermnetnz.org(DermNet), americanhairloss.org(American Hair Loss Association), alz.org(Alzheimer's Association), ourworldindata.org(Our World in Data), aafp.org(AAFP), healthdata.org(GBD IHME)
- 지자체: news.seoul.go.kr(서울시 뉴스), incheon.go.kr(인천시), gwangju.go.kr(광주시), ulsan.go.kr(울산시), daejeon.go.kr(대전시)

### A'. 홈만 확인
- 통계: kosis.kr(국가통계포털)
- 금융·보험: fine.fss.or.kr(금융감독원 파인)
- 학회: koa.or.kr(대한정형외과학회), allergy.or.kr(대한알레르기학회), ksnm.or.kr(대한핵의학회)
- 해외기관: pubmed.ncbi.nlm.nih.gov(PubMed), aad.org(AAD), cancer.org(ACS)
- 연구: kiom.re.kr(한국한의학연구원)
- 보건기관: k-his.or.kr(한국보건의료정보원)
- 지자체: gg.go.kr(경기도), daegu.go.kr(대구시)
- 복지: koddi.or.kr(한국장애인개발원)

### B. 열리나 본문 빈약·자바스크립트(내용 확인 불가)
- 정부부처: mois.go.kr(행정안전부), mpva.go.kr(국가보훈부), moel.go.kr(고용노동부), ftc.go.kr(공정거래위원회), me.go.kr(기후에너지환경부)
- 법령·제도: scourt.go.kr(대법원), law.go.kr(국가법령정보센터), assembly.go.kr(국회)
- 사회보험: 4insure.or.kr(4대사회보험정보연계센터), nps.or.kr(국민연금공단)
- 산업보건: kosha.or.kr(산업안전보건공단)
- 복지: gov.kr(정부24), bokjiro.go.kr(복지로), ssis.or.kr(한국사회보장정보원)
- 금융·보험: insure.or.kr(생명보험협회), kpub.knia.or.kr(손보협회 공시)
- 세무: hometax.go.kr(홈택스)
- 소비자: consumer.go.kr(소비자24)
- 보건기관: e-gen.or.kr(응급의료포털), khidi.or.kr(한국보건산업진흥원), ncmh.go.kr(국립정신건강센터), kfsp.or.kr(생명존중희망재단), nifds.go.kr(식약처 식의약품안전평가원), nrc.go.kr(국립재활원), bloodinfo.net(혈액정보)
- 연구: cris.nih.go.kr(임상연구정보서비스), ndsl.kr(NDSL)
- 학회: kams.or.kr(대한의학회), diabetes.or.kr(대한당뇨병학회), kasl.org(대한간학회), circulation.or.kr(대한심장학회), korl.or.kr(대한이비인후과학회), ksn.or.kr(대한신장학회), neuro.or.kr(대한신경과학회), kacp.or.kr(대한치주과학회), ksbmr.org(대한골대사학회), ksog.org(대한산부인과학회), lungkorea.org(대한결핵및호흡기학회), geriatrics.or.kr(대한노인병학회), rheumatology.or.kr(대한류마티스학회), painfree.or.kr(대한통증학회), kscn.or.kr(한국임상영양학회)
- 의료단체: kpanet.or.kr(대한약사회)
- 병원: samsunghospital.com(삼성서울병원), khmc.or.kr(경희의료원), kumc.or.kr(고려대의료원), gilhospital.com(가천대길병원), cnuh.co.kr(충남대병원), cbnuh.or.kr(충북대병원), jbuh.co.kr(전북대병원), cuh.co.kr(대구가톨릭대병원), seoulmc.or.kr(서울의료원), wkuh.org(원광대병원), emc.ac.kr(대전을지대병원), uuh.ulsan.kr(울산대병원)
- 해외기관: healthdirect.gov.au(healthdirect), link.springer.com(Springer), clinicaltrials.gov(ClinicalTrials), iris.who.int(WHO IRIS)
- 식품: koreanfood.rda.go.kr(국가표준식품성분표), haccp.or.kr(한국식품안전관리인증원), khff.or.kr(한국건강기능식품협회)

### C. robots.txt가 AI 봇 접근을 막음 (링크로 거는 것만 가능)
- 법령·제도: likms.assembly.go.kr(국회 입법정보)
- 금융·보험: knia.or.kr(손해보험협회), pub.insure.or.kr(생보협회 공시)
- 보건기관: drugsafe.or.kr(한국의약품안전관리원), kcgp.or.kr(한국도박문제예방치유원)
- 학회: kaim.or.kr(대한내과학회), radiology.or.kr(대한영상의학회), pathology.or.kr(대한병리학회), kscp.org(한국임상약학회)
- 의료단체: koreanurse.or.kr(대한간호협회), kaot.org(대한작업치료사협회), krta.or.kr(대한방사선사협회), kshp.or.kr(한국병원약사회)
- 병원: pnuh.or.kr(부산대병원), snudh.org(서울대치과병원), kuh.ac.kr(건국대병원)
- 해외기관: jamanetwork.com(JAMA Network), nature.com(Nature), thelancet.com(Lancet), uptodate.com(UpToDate), healthychildren.org(AAP HealthyChildren), bad.org.uk(British Association of Dermatologists)
- 연구: kci.go.kr(한국학술지인용색인), riss.kr(RISS), kiss.kstudy.com(KISS), scienceon.kisti.re.kr(ScienceON), jkms.org(대한의학회지 JKMS)
- 지자체: sejong.go.kr(세종시)
- 식품: kfia.or.kr(한국식품산업협회)

### D. 접속 실패
- 502 터널(19): glaw.scourt.go.kr, nid.or.kr, helpline.nih.go.kr, kodc.or.kr, gastro.or.kr, gien.or.kr, ksot.org, kneca.or.kr, kahr.or.kr, caumc.or.kr, jejunuh.or.kr, swhospital.or.kr, chosunh.com, health.seoul.go.kr, nprc.or.kr, oasis.kiom.re.kr, kdpia.or.kr, nosmk.khealth.or.kr, kafsp.or.kr
- HTTP 400(1): comwel.or.kr
- 연결 끊김·타임아웃(23): kca.go.kr, longtermcare.or.kr, kda.or.kr, kma.org, sleepmed.or.kr, urology.or.kr, thyroid.or.kr, ophthalmology.org, cancer.or.kr, ksid.or.kr, kosso.or.kr, eumc.ac.kr, hematology.or.kr, cmcseoul.or.kr, knpa.or.kr, kscp.or.kr, kao.or.kr, kapd.org, dsmc.or.kr, yuhs.ac, busan.go.kr, knta.or.kr, kosmi.org
- 403/WAF(16): mothersafe.or.kr, cdc.gov, mayoclinic.org, hopkinsmedicine.org, cochranelibrary.com, heart.org, bmj.com, nejm.org, academic.oup.com, sciencedirect.com, onlinelibrary.wiley.com, medscape.com, statpearls.com, mountsinai.org, oecd.org, oecd-ilibrary.org
- HTTP 302(1): e-insmarket.or.kr
- SSL 인증서(4): kaid.or.kr, gnuh.co.kr, drugfree.or.kr, kash.or.kr
- HTTP 000(1): canada.ca

## 활용 메모
- 탈모·피부: 대한피부과학회(국내 학회 직접 자료)와 JKMA 논문으로 서울대병원·MSD 자료를 보강한다
- 암 검진·비용: 국가암정보센터가 국가암검진 대상·비용 근거로 가장 직접적이다(비용 비율은 개정되므로 날짜 확인)
- 연말정산·세제: 국세청 안내 페이지(국세상담센터는 열리지 않음)와 법령은 국가법령정보센터
- 약·허가 문서: 식약처 의약품안전나라는 기존 사용, 해외 허가는 EMA EPAR 전문을 열 수 있다
- 논문: 국내는 JKMA·KoreaMed Synapse가 본문까지 열리고, PMC 본문은 열 수 없어 PubMed 초록과 사용자 제공 PDF로 대체한다
- 학회 사이트 다수(내과·당뇨·간·심장·안과·비뇨의학 등)는 접속이 끊기거나 본문이 비어 있어 사용자 화면 제공이 필요하다
