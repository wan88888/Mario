import json
import os

from .. import constants as c


LEVELS_DIR = os.path.dirname(os.path.abspath(__file__))

REQUIRED_KEYS = (
    'id', 'next_level', 'background', 'mario_spawn_x', 'ground', 'pipes',
    'steps', 'bricks', 'coin_boxes', 'enemy_waves', 'checkpoints',
    'flagpole', 'respawn',
)

REQUIRED_FLAGPOLE_KEYS = (
    'flag', 'pole_x', 'pole_ys', 'finial', 'score_x', 'castle_flag',
)

REQUIRED_RESPAWN_KEYS = ('threshold_x', 'camera_x')

REQUIRED_CHECKPOINT_NAMES = frozenset({'flagpole', 'castle'})
ALLOWED_ENEMY_TYPES = frozenset({c.GOOMBA, c.KOOPA})
ALLOWED_DIRECTIONS = frozenset({c.LEFT, c.RIGHT})


class LevelConfigError(ValueError):
    """Raised when a level definition fails validation."""


def normalize_level(level):
    """Expand JSON conveniences into the runtime level dict."""
    level = json.loads(json.dumps(level))
    for rect in level.get('ground', []):
        if len(rect) > 1 and rect[1] == 'ground':
            rect[1] = c.GROUND_HEIGHT
    if isinstance(level.get('sky'), list):
        level['sky'] = tuple(level['sky'])
    return level


def load_level_file(path):
    with open(path) as handle:
        return normalize_level(json.load(handle))


def load_levels(directory=LEVELS_DIR):
    """Load every *.json file in the levels directory."""
    loaded = {}
    for name in sorted(os.listdir(directory)):
        if not name.endswith('.json'):
            continue
        path = os.path.join(directory, name)
        level = load_level_file(path)
        level_id = level.get('id')
        if not level_id:
            raise LevelConfigError('{} is missing id'.format(path))
        if level_id in loaded:
            raise LevelConfigError('duplicate level id {}'.format(level_id))
        loaded[level_id] = level
    if not loaded:
        raise LevelConfigError('no JSON levels found in {}'.format(directory))
    return loaded


def discover_first_level(levels):
    referenced = {item.get('next_level') for item in levels.values()}
    starts = [level_id for level_id in levels if level_id not in referenced]
    if len(starts) == 1:
        return starts[0]
    return min(levels)


def validate_level(level, catalog=None):
    """Validate one level config. Returns the level on success."""
    catalog = LEVELS if catalog is None else catalog
    missing = [key for key in REQUIRED_KEYS if key not in level]
    if missing:
        raise LevelConfigError(
            'level {} missing keys: {}'.format(level.get('id'), missing))

    for key in REQUIRED_FLAGPOLE_KEYS:
        if key not in level['flagpole']:
            raise LevelConfigError(
                'level {} flagpole missing {}'.format(level['id'], key))

    for key in REQUIRED_RESPAWN_KEYS:
        if key not in level['respawn']:
            raise LevelConfigError(
                'level {} respawn missing {}'.format(level['id'], key))

    names = {item.get('name') for item in level['checkpoints']}
    if not REQUIRED_CHECKPOINT_NAMES.issubset(names):
        raise LevelConfigError(
            'level {} missing checkpoints {}'.format(
                level['id'], REQUIRED_CHECKPOINT_NAMES - names))

    wave_count = len(level['enemy_waves'])
    level_width = level.get(
        'width',
        max(x + width for x, _, width, _ in level['ground']))
    for wave_index, wave in enumerate(level['enemy_waves']):
        if not wave:
            raise LevelConfigError(
                'level {} enemy wave {} is empty'.format(
                    level['id'], wave_index))
        for definition in wave:
            enemy_type = definition.get('type')
            if enemy_type not in ALLOWED_ENEMY_TYPES:
                raise LevelConfigError(
                    'level {} wave {} has invalid enemy type {}'.format(
                        level['id'], wave_index, enemy_type))
            enemy_x = definition.get('x')
            if not isinstance(enemy_x, int) or not 0 <= enemy_x < level_width:
                raise LevelConfigError(
                    'level {} wave {} has invalid enemy x {}'.format(
                        level['id'], wave_index, enemy_x))
            enemy_y = definition.get('y', c.GROUND_HEIGHT)
            if not isinstance(enemy_y, int):
                raise LevelConfigError(
                    'level {} wave {} has invalid enemy y {}'.format(
                        level['id'], wave_index, enemy_y))
            direction = definition.get('direction', c.LEFT)
            if direction not in ALLOWED_DIRECTIONS:
                raise LevelConfigError(
                    'level {} wave {} has invalid direction {}'.format(
                        level['id'], wave_index, direction))

    referenced_waves = []
    wave_triggers = {}
    for item in level['checkpoints']:
        if 'wave' not in item:
            continue
        wave = item['wave']
        if not isinstance(wave, int) or wave < 0 or wave >= wave_count:
            raise LevelConfigError(
                'level {} checkpoint {} has invalid wave {}'.format(
                    level['id'], item.get('name'), wave))
        referenced_waves.append(wave)
        wave_triggers[wave] = item['x']

    if sorted(referenced_waves) != list(range(wave_count)):
        raise LevelConfigError(
            'level {} must reference every enemy wave exactly once'.format(
                level['id']))

    for wave_index, trigger_x in wave_triggers.items():
        if any(enemy['x'] <= trigger_x
               for enemy in level['enemy_waves'][wave_index]):
            raise LevelConfigError(
                'level {} wave {} enemies must spawn after checkpoint'.format(
                    level['id'], wave_index))

    next_level = level.get('next_level')
    if next_level is not None and next_level not in catalog:
        raise LevelConfigError(
            'level {} next_level {} is not defined'.format(
                level['id'], next_level))

    if level['background'] == 'generated' and 'sky' not in level:
        raise LevelConfigError(
            'generated background for {} requires sky'.format(level['id']))

    return level


def validate_all_levels(catalog=None):
    """Validate every registered level. Returns the catalog."""
    catalog = LEVELS if catalog is None else catalog
    for level in catalog.values():
        validate_level(level, catalog)
    return catalog


def get_level(level_id):
    """Return a validated level definition, falling back to the first level."""
    level = LEVELS.get(level_id, LEVELS[FIRST_LEVEL])
    return validate_level(level)


def get_next_level(level_id):
    """Return the next level id, or None after the final available level."""
    return get_level(level_id).get('next_level')


LEVELS = load_levels()
FIRST_LEVEL = discover_first_level(LEVELS)
validate_all_levels()
