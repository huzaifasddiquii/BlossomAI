"""
The part of PetalPrint that was trained for this project: small heads on top of the pretrained network.

  features   photo view (224 x 224) -> 576 numbers, made by model/backbone.onnx
  embed      the pretrained normalisation, then every vector gets the same length
  Head       a straight layer plus a small hidden layer: 576 numbers -> one score per flower

Needs PyTorch only for training. The app itself runs the finished head with NumPy.
"""
import numpy as np
import torch
from torch import nn


def embed(x, norm_w, norm_b):
    x = np.asarray(x, np.float32)
    mean = x.mean(1, keepdims=True)
    z = (x - mean) / np.sqrt(((x - mean) ** 2).mean(1, keepdims=True) + 1e-5) * norm_w + norm_b
    return (12 * z / np.linalg.norm(z, axis=1, keepdims=True)).astype(np.float32)


class Head(nn.Module):
    def __init__(self, classes, hidden=1024, drop_in=.1, drop=.4, size=576):
        super().__init__()
        self.straight = nn.Linear(size, classes)
        self.inner = nn.Sequential(nn.Dropout(drop_in), nn.Linear(size, hidden), nn.ReLU(), nn.Dropout(drop), nn.Linear(hidden, classes))

    def forward(self, x):
        return self.straight(x) + self.inner(x)

    def arrays(self):
        """the same head as plain NumPy arrays, in the form that heads.npz uses"""
        a, b, c = self.straight, self.inner[1], self.inner[4]
        n = lambda t: t.detach().cpu().numpy().astype(np.float32)
        return dict(species_w=n(a.weight), species_b=n(a.bias) + n(c.bias), species_in=n(b.weight), species_in_b=n(b.bias), species_out=n(c.weight))


def fit(x, y, make, steps=1500, lr=4e-3, weight_decay=2e-2, smoothing=.05, batch=2048, seed=0, teacher=None, log=None):
    """x: embedded features, y: class numbers. One-cycle learning rate, AdamW.
    teacher: (scores, weight) keeps an old head's answers while something new is learned"""
    torch.manual_seed(seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    x, y = torch.as_tensor(np.array(x)).to(dev), torch.as_tensor(np.array(y)).long().to(dev)
    net = make().to(dev).train()
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=weight_decay)
    plan = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps, pct_start=.1)
    n, k = len(y), 0
    batch = min(batch, n)
    order = torch.randperm(n, device=dev)
    for s in range(steps):
        if k + batch > n:
            order, k = torch.randperm(n, device=dev), 0
        q = order[k:k + batch]
        k += batch
        opt.zero_grad()
        out = net(x[q])
        loss = nn.functional.cross_entropy(out, y[q], label_smoothing=smoothing)
        if teacher is not None:
            t, w = teacher
            loss = loss + w * nn.functional.mse_loss(out[:, :t.shape[1]], torch.as_tensor(t).to(dev)[q])
        loss.backward()
        opt.step()
        plan.step()
        if log and (s + 1) % log == 0:
            print(f"step {s + 1}/{steps}  loss {loss.item():.3f}", flush=True)
    return net.cpu().eval()


@torch.no_grad()
def scores(net, x):
    return np.concatenate([net(torch.as_tensor(x[i:i + 20000])).numpy() for i in range(0, len(x), 20000)])
