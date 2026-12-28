import json,evaluate as e
if __name__=='__main__':
    h=e.tune_hand();print(h);json.dump(dict(hand_params=h),open('hand.json','w'))
