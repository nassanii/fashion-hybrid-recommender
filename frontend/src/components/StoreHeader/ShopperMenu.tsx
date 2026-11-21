import { fetchSampleUsers } from "../../api/users";
import { useShopper } from "../../context/shopper";
import { useAsync } from "../../hooks/useAsync";
import { formatCount } from "../../lib/format";

const SAMPLE_SIZE = 10;
const GUEST = "";

/**
 * "Shopping as": Guest, or one of the demo shoppers the recommender knows best (GET /users/sample).
 * Changing it updates ShopperContext, so every page's picks follow.
 */
export function ShopperMenu() {
  const { userId, setUserId } = useShopper();
  const shoppers = useAsync((signal) => fetchSampleUsers(SAMPLE_SIZE, signal), []);

  const list = shoppers.data ?? [];
  // A shopper saved from an earlier visit may not be in today's list: keep it selectable
  const savedButUnlisted = userId !== undefined && !list.some((s) => s.user_id === userId);

  return (
    <label className="store-header__shopper">
      <span className="store-header__shopper-label">Shopping as</span>
      <select
        className="store-header__shopper-select"
        value={userId ?? GUEST}
        onChange={(event) => setUserId(event.target.value === GUEST ? undefined : event.target.value)}
      >
        <option value={GUEST}>Guest</option>
        {savedButUnlisted && <option value={userId}>{userId}</option>}
        {list.map((shopper) => (
          <option key={shopper.user_id} value={shopper.user_id}>
            {shopper.user_id}, {formatCount(shopper.interactions_count)} orders
          </option>
        ))}
      </select>
    </label>
  );
}
