/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   utils.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: zshkukan <zshkukan@student.42amman.com>    +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/06/15 08:55:55 by zshkukan          #+#    #+#             */
/*   Updated: 2026/06/16 18:37:23 by zshkukan         ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "header.h"

int	get_simulation_end(t_table *t)
{
	int	end;

	pthread_mutex_lock(&t->end_lock);
	end = t->simulation_end;
	pthread_mutex_unlock(&t->end_lock);
	return (end);
}

void	set_simulation_end(t_table *t)
{
	t->simulation_end = 1;
}

void	ft_usleep(t_philo *philo, long long ms)
{
	long long	start;

	start = get_time_ms();
	while ((get_time_ms() - start) < ms)
	{
		if (get_simulation_end(philo->table))
			break ;
		usleep(250);
	}
}

void	print_death(t_philo *p)
{
	pthread_mutex_lock(&p->table->print_lock);
	pthread_mutex_lock(&p->table->end_lock);
	if (!p->table->simulation_end)
	{
		p->table->simulation_end = 1;
		printf("%ld %d died\n", get_time_ms() - p->table->start_time, p->id);
	}
	pthread_mutex_unlock(&p->table->end_lock);
	pthread_mutex_unlock(&p->table->print_lock);
}

void	print_status(t_philo *p, char *status)
{
	pthread_mutex_lock(&p->table->print_lock);
	pthread_mutex_lock(&p->table->end_lock);
	if (!p->table->simulation_end)
		printf("%ld %d %s\n", get_time_ms() - p->table->start_time,
			p->id, status);
	pthread_mutex_unlock(&p->table->end_lock);
	pthread_mutex_unlock(&p->table->print_lock);
}
