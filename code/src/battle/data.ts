import characters from '../../../data/characters.json';
import encounters from '../../../data/encounters.json';
import enemies from '../../../data/enemies.json';
import items from '../../../data/items.json';
import kinds from '../../../data/kinds.json';
import levels from '../../../data/levels.json';
import skills from '../../../data/skills.json';
import statuses from '../../../data/statuses.json';
import type { GameData } from './types';

/** data/ 폴더의 JSON 을 한데 모은다. 수치 조정은 JSON 만 고치면 된다. */
export const GAME_DATA: GameData = {
  kinds: kinds as unknown as GameData['kinds'],
  statuses: statuses as unknown as GameData['statuses'],
  characters: characters as unknown as GameData['characters'],
  skills: skills as unknown as GameData['skills'],
  enemies: enemies as unknown as GameData['enemies'],
  encounters: encounters as unknown as GameData['encounters'],
  levels: levels as unknown as GameData['levels'],
  items: items as unknown as GameData['items'],
};
