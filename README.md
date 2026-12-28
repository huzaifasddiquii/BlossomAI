<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner_night.svg">
  <img src="assets/banner_day.svg" width="100%" alt="BlossomAI: names a flower from its shape and pattern, not its colour">
</picture>

### [Open the app: blosomai.streamlit.app](https://blosomai.streamlit.app)

[![tests](https://github.com/huzaifasddiquii/BlossomAI/actions/workflows/tests.yml/badge.svg)](https://github.com/huzaifasddiquii/BlossomAI/actions/workflows/tests.yml)
![Windows, macOS, Linux](https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-tested-7a1642)
![Python](https://img.shields.io/badge/Python-3.10%20to%203.13-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)
![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-CPU-005CED?logo=onnx&logoColor=white)
![Test accuracy](https://img.shields.io/badge/Test%20accuracy-96.0%25-cf1f63)

[What it does](#what-it-does) &nbsp; [Run it](#run-it-on-your-computer) &nbsp; [Results](#results) &nbsp; [How it works](#how-it-works) &nbsp; [Data](#data) &nbsp; [Teach it a new flower](#teach-it-a-new-flower)

https://github.com/user-attachments/assets/8bea0ded-951d-47de-a30a-71231061cc26

<img src="assets/demo.webp" width="900" alt="A lotus painted yellow is recognised as a lotus, then the colour test, a flower vase, paper flowers, the rare Darth Vader flower and a cat">

</div>

## What it does

Upload any photo (JPG, PNG, WEBP, AVIF or HEIC, straight from a website or a phone) or use the camera. The app finds the flower, cuts it out, presses it on a herbarium sheet and writes the label.

| You give it | It answers |
|---|---|
| A lotus painted **yellow** | Still a lotus. It also remarks that a lotus is usually pink or white |
| A photo that is **upside down**, badly cropped, blurred or black and white | The same name |
| A **lily**, an iris, a jasmine ... | The exact kind when the photo shows it: "Oriental Lily", not only "Lily", and "Teddy Bear Sunflower", not only "Sunflower". 216 kinds inside 47 flowers |
| A **flower vase** | Real or artificial flowers, or "probably real, touch one to be sure", and the names of the flowers in it |
| **Handmade or artificial** flowers | "Handmade flower vase. These are not real flowers. They look like they are made of paper", and which flower they copy |
| A **painting** or print of flowers | "A picture of a flower vase", not a real one |
| A flower that is **very tall or wide**, like a titan arum | It looks at the whole of it, from the skirt to the tip of the spike |
| **Several flowers** in one photo | It picks the clearest one and lets you switch to the others |
| A flower it **never learned** | It says so, and names it from general knowledge when it can |
| A **cat**, a car, a cup | "This is not a photo of a flower. It looks like a cat." |

More things to play with:

* **Bouquet scan:** a photo with several flowers gets a numbered pin on each one, with all the names beside it.
* **World map:** 1,949 dots show where the flower grows wild. Its home regions open like a flower.
* **Share card:** a picture for WhatsApp or Instagram with the pressed flower, its name, one story and a QR code.
* **Colour test:** paint the petals yourself and watch whether the name stays the same.
* **Table to download:** filter the library, for example poisonous flowers in bloom in March, and get exactly those as a `.csv` or Excel file. Every row links to Wikipedia and to the plant's own page at Kew Gardens, and for every poisonous flower to the place on Wikipedia that says so.
* **Second opinion:** when the model is not certain, the app can ask Pl@ntNet, a free research service (see below).

The library holds 606 flowers: garden flowers, Indian flowers from mogra to palash, and 174 rare or unusual ones such as the bat flower, the jade vine, Rafflesia, the flying duck orchid, the Darth Vader flower and the Queen of the Andes. For each of them it shows the correct name, Hindi name, scientific name, family, season, what makes it special, uses (perfume, worship, medicine, food ...), where the name comes from, who described it and when, and a warning if it is poisonous.

<table>
<tr>
<td width="50%"><img src="assets/shot_home.jpg" alt="Start page"><p align="center"><sub>Start page. The lotus keeps changing colour, its label does not</sub></p></td>
<td width="50%"><img src="assets/shot_dark.jpg" alt="Dark theme"><p align="center"><sub>Dark theme: the garden at night</sub></p></td>
</tr>
<tr>
<td><img src="assets/shot_lily.jpg" alt="An exact name"><p align="center"><sub>Not only "Lily": the exact kind, and the two that come next</sub></p></td>
<td><img src="assets/shot_vase.jpg" alt="A flower vase"><p align="center"><sub>A flower vase: are the flowers real, and what are they?</sub></p></td>
</tr>
<tr>
<td><img src="assets/shot_library.jpg" alt="The library as a list with links"><p align="center"><sub>Poisonous flowers that bloom in March, each with its proof, to download as a table</sub></p></td>
<td><img src="assets/shot_tall.jpg" alt="A very tall flower"><p align="center"><sub>A very tall flower is seen as a whole</sub></p></td>
</tr>
<tr>
<td><img src="assets/shot_decided.jpg" alt="How it decided"><p align="center"><sub>How it decided: outline, chosen flower and heatmap</sub></p></td>
<td><img src="assets/shot_colour.jpg" alt="Colour test"><p align="center"><sub>Colour test: six versions of the same photo</sub></p></td>
</tr>
</table>

## Run it on your computer

You need an internet connection the first time, and about 1.5 GB of free space. First get the project: press the green **Code** button above, choose **Download ZIP** and unpack it, or use `git clone https://github.com/huzaifasddiquii/BlossomAI.git`.

### The easy way: one double-click

| System | What to do |
|---|---|
| **Windows** | Unpack the whole ZIP, open the folder and double-click `start_windows.bat`. If Windows shows a blue warning, choose *More info*, then *Run anyway* |
| **Mac** | Open Terminal, type `bash ` (with the space), drag `start_mac.command` into the window and press Enter |
| **Linux** | `bash start_mac.command` |

The first start does everything by itself and takes 2 to 10 minutes. After that the app opens in seconds. Close the window to stop it.

1. It looks for Python 3.10 to 3.13. If there is none, it installs Python 3.12 (on Windows for your user only, without administrator rights).
2. It makes a private environment in the folder `.venv` and installs the exact package versions that were tested together ([`requirements-lock.txt`](requirements-lock.txt)). Nothing else on the computer changes.
3. It tests every package, then it opens the app in the browser. The app is visible only on this computer.

If the internet breaks off or the folder is moved to another computer, just start it again: it notices what is missing and repairs it. When something goes wrong it says why in one sentence, and the details are in `setup.log`. To remove everything, delete the folder.

### The same by hand

For this way you install [Python](https://www.python.org/downloads/) 3.10 to 3.13 yourself.

<table>
<tr><th>Windows (PowerShell)</th><th>Mac and Linux (Terminal)</th></tr>
<tr><td>

```powershell
git clone https://github.com/huzaifasddiquii/BlossomAI.git
cd BlossomAI
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

</td><td>

```bash
git clone https://github.com/huzaifasddiquii/BlossomAI.git
cd BlossomAI
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

</td></tr>
</table>

The app opens at `http://localhost:8501`. Press `Ctrl + C` in the window to stop it.

<details>
<summary><b>Something does not work?</b></summary>

| Message | What helps |
|---|---|
| `py` or `python3` is not found | Install Python from python.org. On Windows tick *Add python.exe to PATH* in the first window |
| `Port 8501 is already in use` | Add `--server.port 8600` to the last command |
| No matching distribution for `onnxruntime` | Your Python is older than 3.10 or newer than 3.13. Install 3.12 and delete the folder `.venv` |
| The page stays empty | Wait a minute at the first start: the model is being loaded |

</details>

Run the tests: `pip install -r requirements-dev.txt`, then `pytest -q` (2814 tests). GitHub runs them on Windows, macOS and Linux after every change, and also starts the app there with the two start files. Once a month it also opens every Wikipedia link of the app and reads the pages that prove which flowers are poisonous.

## Results

Tested on photos that were never used for training. Copies and near copies of the same photo were kept on one side of the split. All 352 mistakes behind the first number were checked by eye: 271 are clear mistakes of the model, in 41 the label is wrong and the model is right, 18 photos show some other flower, and 22 are unclear. The table keeps the stricter number.

| Test | Photos | Result |
|---|--:|--:|
| Unseen photos of the 606 flowers | 8,945 | **96.0%** |
| ... the 137 flowers of the first version (up to 180 training photos each) | 5,468 | **97.7%** |
| ... the 130 newer, often rare flowers (about 28 training photos each) | 1,156 | **95.8%** |
| ... the 339 newest flowers (about 21 training photos each) | 2,321 | **92.1%** |
| **The whole app** on a random part of these photos (before the finder learned the shapes of the whole library: 94.7%) | 1,000 | **96.1%** |
| The whole app on 141 flowers with unusual shapes, like titan arum and kangaroo paw (before: 88.2%) | 400 | **91.8%** |
| Flower found and outlined (before: 90.2%) | 1,000 | **99.7%** |
| The right name is among the first three | 8,945 | **98.3%** |
| Cross-check: 20 of the flowers, photographed for a collection that was not used to train them | 765 | **89.2%** |
| Colours changed (painted yellow, painted blue, all colours turned) | 12,249 | **84.5%** |
| Several flowers in one picture (home-made scenes): chosen flower named correctly | 200 | **98.0%** |
| Several flowers in one picture: flowers found | 703 | **96.6%** |
| Flowers from 25 species it never learned: noticed as unknown | 660 | **80.6%** |
| Pictures without a flower: turned away | 514 | **97.7%** |
| Double and black garden varieties (Teddy Bear sunflower, double Lenten rose, black petunia), before they were learned: 69.8% | 43 | **100.0%** |
| Exact kinds (216 kinds inside 47 flowers), when the app names one | 742 | **93.4%** |
| Handmade flowers of paper, wool, cloth, glass or metal noticed | 340 | **81.8%** |
| Plastic and silk flowers noticed | 463 | **58.5%** |
| Plastic and silk flowers in a vase noticed, or at least called "may be artificial" | 114 | **71.0%** |
| Paintings and prints of flowers recognised as pictures | 980 | **96.8%** |
| Growing flowers wrongly called artificial or handmade (lower is better) | 500 | **0.8%** |
| Cut flowers in bouquets and vases wrongly called artificial or handmade (lower is better) | 837 | **6.3%** |
| Flower vases noticed | 615 | **89.8%** |
| Oxford Flowers-102, official test, same recipe with only 10 training photos per flower ([notebook 02](notebooks/02_train_the_flower_head.ipynb)) | 6,149 | **99.6%** |

**Damage test.** The same 4,083 photos, damaged on purpose. "Plain" is the same network trained without spoiled photos.

| Damage | Plain | BlossomAI |
|---|--:|--:|
| Normal photo | 94.4% | **94.5%** |
| Petals painted yellow | 65.1% | **85.4%** |
| Petals painted blue | 53.1% | **83.6%** |
| All colours turned | 61.6% | **84.6%** |
| Black and white | 63.8% | **83.0%** |
| Negative | 93.7% | **94.0%** |
| Petals nearly black | 62.7% | **83.6%** |
| Upside down | 87.3% | **91.0%** |
| Turned on its side | 89.2% | **91.4%** |
| Only a third of the photo left | 91.5% | **91.8%** |
| Flower small in the frame | 56.6% | **68.1%** |
| Blurred and heavily compressed | 79.9% | **84.1%** |
| Very dark | 94.0% | **93.8%** |

**The whole app on spoiled photos**, from the photo file to the final answer, on 7,917 mixed photos and measured before the last lesson of the finder: 91.5% of normal photos, 81.3% of photos painted yellow or blue, 80.3% of black and white ones, 86.8% of upside-down ones, 90.7% of negatives, 80.1% of photos with nearly black petals and 87.4% of photos cut down to a third got the right name. It needs about 0.9 seconds per photo on two processor cores.

## From the first notebook to this app

The project began with `FlowerClassification.ipynb`: 120 iris flowers, four lengths in centimetres, a network of 2,371 weights. [`notebooks/01`](notebooks/01_check_of_the_first_notebook.ipynb) runs it again and shows why it could not grow into this app: it has no input for a photo, its test has only 24 rows, its accuracy moves between 67% and 100% from run to run, and for a single flower it returns NaN.

## How it works

```
photo
  │  four tiles + two views
  ▼
TinyViT-21M (pretrained on ImageNet-22k, frozen) ──► finder: outline and position of every flower
  │                                                     │
  │   close-ups of the chosen flower  ◄─────────────────┘
  ▼
576 numbers per view
  ├─► flower gate ........ is there a flower at all?
  ├─► species head ....... which of 606 flowers?          (trained here on 353,454 views)
  ├─► exact kind ......... which of 216 kinds, compared only inside the same flower
  ├─► vase and material .. in a vase? real, plastic, paper, cloth, glass or clay?
  │                        in doubt: up to 10 close-ups of the bunch, the surface of the petals, the name flower by flower
  ├─► familiar check ..... does it really belong to the list?
  └─► general names ...... 2,820 other plants, everyday things
```

* **Shape before colour.** Every training photo was also shown repainted, with turned colours, grey, as a negative, rotated, cropped, small in the frame, blurred and compressed.
* **Light enough for a free server.** ONNX Runtime on a CPU. No TensorFlow or PyTorch in the app.
* **Honest answers.** The percentages are calibrated on separate photos, and three different "I am not sure" answers exist: not certain, not in the library, not a flower.

## Data

74,714 photos of 606 flowers were collected from 18 public collections. A second model and a check by eye looked for wrong labels: 475 were corrected, and 3,223 photos that were doubtful or showed no open flower were kept out of training. The model learned from 32,354 of them, at most about 180 per flower, and more where it had to learn exact kinds, so that common flowers do not dominate, and from 7,090 pictures without a flower. Three stylised pictures that an earlier version got wrong were added to the training by hand. Copies of the same photo never appear in both training and test, and neither do photos of the newer flowers by the same person. For the five newest groups of exact kinds the test came first; the final version then learned from their test photos too.

| Source | What it added | Photos |
|---|---|--:|
| [Petals to the Metal (Halle-Astra)](https://github.com/Halle-Astra/flowers_dataset) | 104 garden and wild flowers | 8,630 |
| [Oxford Flowers-102 (liran121211)](https://github.com/liran121211/CNN-VGG-YOLOV5-102Flowers) | 102 flowers, the standard test set of the field | 6,231 |
| [FlowerRecognition (Feodoros)](https://github.com/Feodoros/FlowerRecognition) | lotus, water lily, tulip, dandelion and others | 2,216 |
| [House plant species (Vatsalyakrish02)](https://github.com/Vatsalyakrish02/House_plant_species) | flowering house plants, and leaves as counter-examples | 2,537 |
| [Flower Recognition (RimpleDabas)](https://github.com/RimpleDabas/Flower-Recognition-AI-ML-Model) | 16 common flowers | 858 |
| [Flower images (friskyspock)](https://github.com/friskyspock/flower-images-classification) | lily, lotus, orchid, sunflower, tulip | 767 |
| [datasetFlowers (JL1704)](https://github.com/JL1704/datasetFlowers) | hydrangea, bougainvillea, tecoma, lantana and others | 1,139 |
| [FlowerClassifier (LizChiz)](https://github.com/LizChiz/FlowerClassifier) | 14 garden flowers | 511 |
| [Flower classification (Bamerrysha-Marngar)](https://github.com/Bamerrysha-Marngar/image_flower_classification_using_cnn) | lotus, water lily, lily, sunflower, tulip | 404 |
| [Flower Identification (shreelakshmi352-bhat)](https://github.com/shreelakshmi352-bhat/Flower_Identification) | Indian flowers: crossandra, ixora, crape jasmine and others | 774 |
| [FlowerImgRecognition (NUrZAHin)](https://github.com/NUrZAHin/FlowerImgRecognition) | 15 common flowers | 271 |
| [Oxford Flowers-17 (aGIToz)](https://github.com/aGIToz/kFineTuning) | 17 British flowers | 261 |
| [Flowers classification (nickiscool0301)](https://github.com/nickiscool0301/flowersClassification) | baby's breath, and bouquets | 240 |
| [Flowers Dataset (tomiristapen)](https://github.com/tomiristapen/Flowers-Dataset) | peonies | 182 |
| [Wild flowers (aquaruiz)](https://github.com/aquaruiz/Flowers-Dataset) | wild flowers; most of them only for testing unknown flowers | 108 |
| [iNaturalist](https://www.inaturalist.org) | 469 wild, rare and Indian flowers, photographed outdoors by 10,517 people, and exact kinds of lilies, irises and others | 18,520 |
| [Wikimedia Commons](https://commons.wikimedia.org) | exact kinds of garden flowers, some of the rarest flowers, flower vases, paintings, artificial and handmade flowers | 5,600 |
| [Flickr and others, found with Openverse](https://openverse.org) | silk, plastic and wooden flowers, many of them in vases, and double or black garden varieties | 224 |

Plant names, authors, years and native areas come from the **World Checklist of Vascular Plants** (Royal Botanic Gardens, Kew). The texts were written for this project.

## Put it online (Streamlit Community Cloud)

1. Make a new repository on GitHub and upload everything in this folder. The network is stored in two parts, because GitHub's upload page takes files up to 25 MB. The folders `.streamlit` and `.github` are hidden on a Mac: press Cmd + Shift + . in Finder to see them, they have to be uploaded too.
2. Open [share.streamlit.io](https://share.streamlit.io), choose **Create app**, pick the repository, and set the main file to `app.py`.
3. Under **Advanced settings** choose Python 3.12, then press **Deploy**.

## Second opinion from Pl@ntNet (optional)

The app works without it. To switch it on, make a free account at [my.plantnet.org](https://my.plantnet.org) (500 questions a day), copy the API key and save it as a secret, never in the code:

* **Streamlit Community Cloud:** open the app's settings, then *Secrets*, and write `PLANTNET_KEY = "your key"`
* **On your computer:** the same line in a new file `.streamlit/secrets.toml`. Git ignores this file

When the own model is certain, a photo is sent only after a click. When it is not certain, the app asks by itself.

## Teach it a new flower

Collect 15 or more photos in one folder, then:

```bash
pip install torch
python train/add_flower.py dead_nettle photos/dead_nettle
```

The script learns the flower in a few minutes on a normal laptop, checks that the old flowers are still recognised, and saves only when that check passes. In a trial it learned the purple dead-nettle from 25 photos and then recognised all 35 other photos of it, while the result for the old flowers stayed the same (87.2% instead of 87.1% on spoiled photos).

## Project structure

```
start_windows.bat       installs what is missing and starts the app with one double-click
start_mac.command       the same for Mac and Linux
app.py                  the page people see first
pages/                  flower library, how it was built
flower_engine.py        the model logic, no Streamlit inside
ui.py  glyphs.py        drawing: sheet, season wheel, 606 flower drawings
report.py  share.py     the PDF sheet and the share card
second_opinion.py       asks Pl@ntNet, if a key is set
export.py               the library as a .csv or Excel table
fresh.py                loads changed files after an update from GitHub
data/                   facts of the 606 flowers, Kew facts of the other plants, test results
model/                  the network in two parts, the finder, the trained heads
train/                  photo damage, head training, add_flower.py, photo credits
notebooks/              check of the first notebook, training step by step
tools/                  the steps of the double-click start, the artwork of the app, the check of every Wikipedia link
tests/                  data, model and page tests
```

## Limits

* It learned 606 flowers. About one in 5 flowers from outside that list still gets a wrong name from the library.
* The 469 newer flowers were learned from about 10 to 90 photos each, the older ones from up to 180. So a newer flower is a little less safe, above all when its colours were changed: 81% right when painted yellow, against 95% for the first 137.
* Nearly black petals hide the pattern. 84% of such photos are still named correctly.
* A flower that is small in a wide photo is harder: 68% right instead of 94%. Move closer.
* Close relatives look alike. Hibiscus and Rose of Sharon, the daisies, or the white and the black bat flower are sometimes taken for each other.
* The exact kind is known for 47 flowers only. Orchids of one group, aloes and cacti still get the name of the group, and garden hybrids can look like each other. A garden variety such as 'Mister Lincoln' or 'Double Ellen Green' cannot be proven from a photo, because many varieties share the same shape and colour.
* Good silk and plastic flowers look real. 59% of them were noticed and another 18% got a "may be artificial", against 82% of flowers made of paper, wool, cloth, glass or metal. In a vase they are hardest: 71% of the silk bunches were noticed or doubted. And 6% of real cut flowers in bouquets and vases were wrongly called artificial.
* Poison warnings describe the plant. They do not say anything about the one in your photo.
* The network was prepared by others on millions of public web pictures. Some of the public test photos could be among them, so the fairest test is a photo you took yourself.

## Licences and thanks

* The artwork of the app (washes, boughs, petals, flower drawings) is drawn by the code in `tools/` and `glyphs.py`.
* TinyViT weights: Microsoft, MIT licence. Fonts: Rozha One and Mukta, SIL Open Font License.
* The photo collections belong to their authors. Only 24 sample photos are included here. Several collections do not state a licence, so ask before using the photos for anything commercial.
* The photos of the 469 newer flowers and of most exact kinds were shared on [iNaturalist](https://www.inaturalist.org) under Creative Commons licences, most of them for non-commercial use only. Every photo and its author is listed in [`train/photo_credits.csv`](train/photo_credits.csv). This project is made for learning. Please keep it non-commercial.
* Vases, bouquets, artificial flowers and garden forms: photos from [Wikimedia Commons](https://commons.wikimedia.org) and from Flickr (found with [Openverse](https://openverse.org)), each with its author and licence in [`train/photo_credits_commons.csv`](train/photo_credits_commons.csv).
* Sample photos of vases, the lily and the garden varieties: [Stargazer lily](https://commons.wikimedia.org/wiki/File:Lilium_Oriental_hybrid_--_Lilium_orientalis_-_%27Stargazer%27.jpg) by Jim Evans (CC BY-SA 4.0), [peonies in a vase](https://commons.wikimedia.org/wiki/File:Alisa_Anton_2016-06-20_(Unsplash).jpg) by Alisa Anton (CC0), [origami flowers](https://commons.wikimedia.org/wiki/File:Origami(Paper)_flowers.jpg) by Orin Zebest (CC BY 2.0), [woolen flowers](https://commons.wikimedia.org/wiki/File:Woolen_flowers_01.jpg) by The open draft (CC BY-SA 4.0), [Teddy Bear sunflower](https://commons.wikimedia.org/wiki/File:Sunflower_Armenia.jpg) by Armenak Margarian (CC BY-SA 4.0), [double Lenten rose](https://www.flickr.com/photos/15181848@N02/53586418782) by amandabhslater (CC BY-SA 2.0), [black petunia](https://commons.wikimedia.org/wiki/File:Petunien_(schwarz).JPG) by Blumen.de (CC BY-SA 4.0), [American wisteria](https://www.inaturalist.org/observations/17640243) by Joseph D Kurtz (CC BY 4.0)
* Sample photos of rare flowers: white bat flower by gancw1, flying duck orchid by andrew_thornhill, Brahma Kamal by phiroza, happy aliens by ariadnat, all from iNaturalist, licence CC BY 4.0. Medusa orchid by jonleebotany from iNaturalist (CC0). [Darth Vader flower](https://commons.wikimedia.org/wiki/File:Jindai_Botanical_Garden_-_Aristolochia_Salvadorensis.jpg) by Hyo-tan (CC BY-SA 4.0), [Queen of the Andes](https://commons.wikimedia.org/wiki/File:Puya_raimondii_h%C3%A1bito.jpg) by Pepe Roque (CC BY-SA 3.0) and [Peruvian giant slipper](https://commons.wikimedia.org/wiki/File:Phragmipedium_kovachii_bloom.jpg) by Achamore (CC0) from Wikimedia Commons.
* Plant names: WCVP, Royal Botanic Gardens, Kew, CC BY. Everyday words: WordNet, Princeton University.
* The finder's outlines were drawn with the help of [MobileSAM](https://github.com/ChaoningZhang/MobileSAM), Apache 2.0. The app itself does not contain it.

## Author

**Huzaifa Siddiqui**, AIML Engineer

[![GitHub](https://img.shields.io/badge/GitHub-huzaifasddiquii-181717?logo=github)](https://github.com/huzaifasddiquii)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Huzaifa%20Siddiqui-0A66C2?logo=linkedin)](https://www.linkedin.com/in/huzaifa-siddiqui-393b08247)
