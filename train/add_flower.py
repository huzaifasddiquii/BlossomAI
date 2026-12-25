"""
Teach BlossomAI one more flower, or show it more photos of a flower it already knows.

    pip install torch
    python train/add_flower.py dead_nettle photos/dead_nettle

photos/dead_nettle is a folder with 15 or more photos of that flower. Every fifth photo is kept for testing.
The new head is saved only when the old flowers are still recognised. The previous files are kept as *.bak.
A new flower also needs its facts in data/flowers.json; the script adds an empty entry for you to fill in.
"""
import argparse
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flower_engine import APP_DIR, FlowerEngine, read_image, square_crop   # noqa: E402
from train.damage import KINDS, centre, damage, random_view                # noqa: E402
from train.heads import Head, embed, scores                                # noqa: E402

MODEL = os.path.join(APP_DIR, "model")
FACTS = os.path.join(APP_DIR, "data", "flowers.json")


def photos(folder):
    out = []
    for name in sorted(os.listdir(folder)):
        try:
            out.append(read_image(open(os.path.join(folder, name), "rb").read()))
        except (ValueError, IsADirectoryError):
            print("  skipped, not a picture:", name)
    return out


def close_up(engine, im):
    """the photo cut down to its main flower, with some space around it"""
    r = engine.analyse(im, force=True)
    return square_crop(im, r["box"], 0.25, s=480)[0] if r["found"] else im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("flower", help="short name without spaces, for example dead_nettle")
    ap.add_argument("folder", help="folder with photos of this flower")
    ap.add_argument("--views", type=int, default=14, help="spoiled copies per photo (default 14)")
    ap.add_argument("--force", action="store_true", help="save even when the check fails")
    a = ap.parse_args()

    engine = FlowerEngine()
    h, info = engine.h, engine.info
    bank = np.load(os.path.join(APP_DIR, "train", "bank.npz"))
    old_x, old_y, hold = embed(bank["x"], h["norm_w"], h["norm_b"]), bank["y"].astype(int), bank["hold"]
    classes = list(info["classes"])
    new = a.flower not in classes
    if new:
        classes.append(a.flower)
    c = classes.index(a.flower)

    ims = photos(a.folder)
    if len(ims) < 8:
        sys.exit(f"Only {len(ims)} photos found. Please collect at least 15.")
    print(f"{len(ims)} photos. Looking at each one ...")
    ims = [close_up(engine, im) for im in ims]
    test, train = ims[::5], [im for i, im in enumerate(ims) if i % 5]
    r = np.random.RandomState(0)
    views = [centre(im) for im in train] + [random_view(im, r) for im in train for _ in range(a.views)]
    new_x = embed(engine.run(views), h["norm_w"], h["norm_b"])
    tests = {k: embed(engine.run([damage(im, k, r) for im in test]), h["norm_w"], h["norm_b"]) for k in KINDS}

    # start from the present head, so that nothing already learned is lost
    n_old = len(info["classes"])

    def start():
        import torch
        net = Head(len(classes), hidden=h["species_in"].shape[0], drop=.2)
        with torch.no_grad():
            put = lambda p, v: p[:v.shape[0]].copy_(torch.as_tensor(v))
            for p, v in ((net.straight.weight, h["species_w"]), (net.straight.bias, h["species_b"]), (net.inner[1].weight, h["species_in"]), (net.inner[1].bias, h["species_in_b"]), (net.inner[4].weight, h["species_out"])):
                put(p, v)
            net.inner[4].bias.zero_()
            if new:
                net.straight.weight[c] = torch.as_tensor(h["species_w"].mean(0))
                net.straight.bias[c] = float(h["species_b"].mean())
                net.inner[4].weight[c] = torch.as_tensor(h["species_out"].mean(0))
        return net

    keep = ~hold
    times = max(1, round(60 / len(views)))
    x = np.concatenate([old_x[keep]] + [new_x] * times)
    y = np.concatenate([old_y[keep], np.full(len(new_x) * times, c)])
    before = engine.species_logits(bank["x"].astype(np.float32))
    # the present head is the teacher, but only for the old photos
    teacher = np.concatenate([before[keep], np.zeros((len(new_x) * times, n_old), np.float32)])
    old_row = np.concatenate([np.ones(keep.sum()), np.zeros(len(new_x) * times)]).astype(np.float32)
    net = train_head(x, y, teacher, old_row, start)

    now = scores(net, old_x)
    acc = lambda s: float((s[hold].argmax(1) == old_y[hold]).mean())
    a0, a1 = acc(before), acc(now)
    right = {k: float((scores(net, v).argmax(1) == c).mean()) for k, v in tests.items()}
    print(f"\nOld flowers, kept-back photos : {100 * a0:.1f}% before, {100 * a1:.1f}% now")
    print(f"{a.flower}, {len(test)} kept-back photos : {100 * right['clean']:.0f}% right, {100 * np.mean([v for k, v in right.items() if k != 'clean']):.0f}% right when damaged")
    ok = a1 > a0 - .01 and right["clean"] >= .6
    if not ok and not a.force:
        sys.exit("Not saved: the check failed. More or clearer photos usually help. Use --force to save anyway.")

    for name in ("heads.npz", "model_info.json"):
        shutil.copy(os.path.join(MODEL, name), os.path.join(MODEL, name + ".bak"))
    z = {k: v for k, v in np.load(os.path.join(MODEL, "heads.npz")).items()}
    z.update({k: v.astype(np.float16 if v.ndim == 2 else np.float32) for k, v in net.arrays().items()})
    if len(z["free_usual"]) < len(classes):                           # how much the pretrained network usually thinks of other plants when it sees this flower
        other = engine.general_probs(engine.run(views[:len(train)]))[:, h["names_free"] == 1].max(1)
        z["free_usual"] = np.append(z["free_usual"], np.float32(-np.log(other + 1e-4).mean()))
    np.savez_compressed(os.path.join(MODEL, "heads.npz"), **z)
    info["classes"] = classes
    json.dump(info, open(os.path.join(MODEL, "model_info.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # remember the new photos, so that the next flower does not push this one out
    b = dict(x=np.concatenate([bank["x"], engine.run(views[:40]).astype(np.float16)]), y=np.concatenate([bank["y"], np.full(min(40, len(views)), c, bank["y"].dtype)]))
    b["hold"] = np.concatenate([hold, np.arange(min(40, len(views))) % 5 == 0])
    np.savez_compressed(os.path.join(APP_DIR, "train", "bank.npz"), **b)
    print("Saved in the model folder.")
    facts = json.load(open(FACTS, encoding="utf-8"))
    if a.flower not in [f["id"] for f in facts]:
        name = a.flower.replace("_", " ").title()
        facts.append(dict(id=a.flower, name=name, hindi=name, also=name, sci="", authors="", genus_level=False, family="", family_common="", kind="", native="", months=[1], season="Fill in", about=["Fill in"] * 3,
                          uses=[["garden", "Fill in"]], origin="Fill in", history="", described="", discovered="Fill in", pattern="Fill in", tox=0, note="", symbol="", usual_colours=[], year=0, rare=False))
        json.dump(facts, open(FACTS, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"Now open data/flowers.json, go to the end and fill in the facts of {name}.")


def train_head(x, y, teacher, old_row, start, steps=500, lr=8e-4):
    import torch
    from torch import nn
    torch.manual_seed(0)
    x, y, teacher, old_row = (torch.as_tensor(np.array(v)) for v in (x, y, teacher, old_row))
    net = start().train()
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps, pct_start=.2)
    for _ in range(steps):
        q = torch.randint(len(y), (1024,))
        opt.zero_grad()
        out = net(x[q])
        old = ((out[:, :teacher.shape[1]] - teacher[q]) ** 2).mean(1)
        loss = nn.functional.cross_entropy(out, y[q]) + .3 * (old * old_row[q]).mean()
        loss.backward()
        opt.step()
        plan.step()
    return net.eval()


if __name__ == "__main__":
    main()
