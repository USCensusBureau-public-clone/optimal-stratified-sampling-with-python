#!/usr/bin/env python
# coding: utf-8

# In[12]:


#Jonathan Eggleston 
#last updated 3 20 25

#example of how to run the optimal sampling for online panel code
#all these parameters are arbitrary and not based on the results for any one survey

import pprint
from optimal_sampling_online_panel_v1 import optimal_sampling_online_panel#


# In[13]:


#these parameters are for a very simple model with one mean and two strata that all have
#the same parameters except for strata size
#solution will show that with everything being the same, the solution is the Neyman allocation
if __name__ == "__main__":
    n_strata_test=2
    n_topical_test=1

    n_t_test=5
    interest_rate_test = 0.02

    #strata population sizes
    strata_size_test = [0.25, 0.75]

    #ineligibility rate
    inelig_rate_test = [0.05, 0.05]


    response_rate_baseline_test =[0.20,0.20]

    response_rate_topical_test = [0.0]*n_topical_test
    response_rate_topical_test[0] = [0.5,0.5]

    #cost parameters
    cost_per_respondent_baseline_test = [30,30]
    cost_per_nonrespondent_baseline_test = [30,30]
    cost_per_inelig_test = [15,15]

    cost_per_respondent_topical_test = [0.0]*n_topical_test
    cost_per_nonrespondent_topical_test = [0.0]*n_topical_test
    cost_per_respondent_topical_test[0] = [1,1]
    cost_per_nonrespondent_topical_test[0] = [1,1]



    #means and variances of variables
    n_vars_test = [None]*n_topical_test
    n_vars_test[0] = 1

    #logical array indicator which of the variables are domain means
    domain_var_test = [None]*n_topical_test
    domain_var_test[0] = [False]

    mean_param_test = [None]*n_topical_test
    mean_param_test[0] = [0.0]*n_vars_test[0]
    variance_param_test = [0.0]*n_topical_test
    variance_param_test[0] = [0.0]*n_vars_test[0]
    domain_freq_param_test = [None]*n_topical_test
    domain_freq_param_test[0] = [None]*n_vars_test[0]


    mean_param_test[0][0] = [.5,.5]

    var_type=["binary"]

    for v in range(0,n_vars_test[0]):
        if var_type[v] == "binary":
            variance_param_test[0][v] = [x * (1 - x) for x in mean_param_test[0][v]]

    #finally a vector that indicates how important each variable is.  Used to create a 
    #weighted average for the objective function
    importance_weight_test = [None]*n_topical_test
    importance_weight_test[0] = [1.0/n_vars_test[0]]*n_vars_test[0]

    n_sampled_cases_for_budget_test = [x*10000 for x in [.25,.75]]

    scale_factor_test=10000.0
    optimization_eps_test=0.01
    n_sim_test=1000
    n_iter_basinhopping_test=10


    # In[15]:


    solution=optimal_sampling_online_panel(
        n_strata=n_strata_test,
        n_topical=n_topical_test,
        strata_size=strata_size_test, 
        inelig_rate= inelig_rate_test,
        response_rate_baseline=response_rate_baseline_test,
        response_rate_topical=response_rate_topical_test,
        cost_per_respondent_baseline=cost_per_respondent_baseline_test,
        cost_per_respondent_topical=cost_per_respondent_topical_test,
        cost_per_nonrespondent_baseline=cost_per_nonrespondent_baseline_test,
        cost_per_nonrespondent_topical=cost_per_nonrespondent_topical_test,
        cost_per_inelig=cost_per_inelig_test,
        n_vars=n_vars_test,
        n_sampled_cases_for_budget=n_sampled_cases_for_budget_test,
        domain_var=domain_var_test,
        mean_param=mean_param_test,
        variance_param= variance_param_test,
        domain_freq_param = domain_freq_param_test,
        importance_weight = importance_weight_test,
        n_t = n_t_test,
        interest_rate = interest_rate_test,
        n_sim=n_sim_test,
        fix_seed=True,
        seed_no=10,
        scale_factor=scale_factor_test,
        optimization_eps=optimization_eps_test,
        n_iter_basinhopping = n_iter_basinhopping_test,
        start_far_away_solution=True,
        inital_sample_for_replenishment = None
        )



    pprint.pprint(solution)


    # In[ ]:




