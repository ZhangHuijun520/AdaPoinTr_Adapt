"""SBC donor construction: preserve the original registered-seed contract verbatim."""
import ast
import json
import sys

PARENT_SHA = '69bfbf311e6b22e5e09ce45927ac784abfb184a0fd4e6054dff3820a69fa5250'
TARGET = 'base_model.encoder.blocks.blocks.5.attn'
SEED = 2026112101
HEAD_SEED = 2026112402

def need(ok, message):
    if not ok:
        raise ValueError(message)

def seed_builder(parent, oasg, source_sha):
    """Verify frozen source and guard, return the original function WITHOUT rewriting."""
    need(source_sha == PARENT_SHA, 'SBC frozen seeded parent identity')
    old = parent._build
    path, tree = oasg._source(old, source_sha)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == '_build']
    need(len(nodes) == 1 and nodes[0].lineno == old.__code__.co_firstlineno,
         'SBC original constructor source')
    expected = ast.parse("variant != 'M0' or type(seed) is not int or seed not in (2026112101, 2026112102)", mode='eval').body
    need(isinstance(nodes[0].body[0], ast.If)
         and ast.dump(nodes[0].body[0].test) == ast.dump(expected),
         'SBC original registered-seed guard')
    return old

def build_model(q, support, torch, helper, seed, head_seed):
    import importlib
    from easydict import EasyDict
    need(type(seed) is int and seed == SEED and type(head_seed) is int and head_seed == HEAD_SEED,
         'SBC fixed donor and head seed')
    modules = {key: sys.modules[name] for key, name in q['module_names'].items() if name in sys.modules}
    parent, oasg = modules['prime_seeded_parent'], modules['oasg_entry']
    constructor = seed_builder(parent, oasg, q['implementation']['prime_seeded_parent']['sha256'])
    cls = importlib.import_module('models.AdaPoinTr').AdaPoinTr
    config = json.loads(support.exact(q['static_config']).read_bytes())['model']
    with torch.random.fork_rng(devices=[]):
        model, info = constructor(lambda: cls(EasyDict(config)), 'M0', seed, parent.native_mixer,
                                  artificial_fixture=False)
        model, _ = modules['lqi_factory']._install(model, info, parent.native_mixer, False)
        model, _ = modules['scq_factory'].install(model, 'B', None)
        base = model.base_model
        base.forward = oasg._oasg_forward(base)
        torch.random.default_generator.manual_seed(head_seed)
        base.coarse_pred = modules['oasg_head'].ObservationAnchoredHead()
    helper.validate_model(model)
    need(info['seed'] == seed and sum(p.numel() for p in model.parameters()) == 39907012, 'model identity')
    target = model.get_submodule(TARGET)
    need(type(target) is modules['encoder'].BidirectionalSpatialMamba, 'native mixer type')
    return model, target
